# 阶段 9 诊断准备：panel 三镜像刷入后进 fastboot、无 pstore

日期：2026-12-26。实机回传（Vargas 10:32–10:35）：panel 推荐组合
**三个镜像一起刷（含 boot 直接 flash，非 fastboot boot）**，重启进
fastboot；已恢复原系统；仍无 pstore。全部产物 experimental-untested，
本文为本地诊断与下一轮对照准备，不构成刷写许可；刷写前仍须备份清单
+ 明确确认，boot 恢复只许 fastboot boot 临时启动。

## 1. 症状判读：ABL 阶段优先

与 v1 双黑屏（fastboot boot、无 logo、有震动）不同，本轮是**刷入后
重启直接回 fastboot**。这更像 ABL 阶段拒绝/回退（校验失败、选板
失败、启动失败计数触发回退），而不是内核跑起来后挂死在显示链：
内核极早期 panic 通常表现为黑屏/自动重启循环，而非干净地停在
fastboot。三变量（boot+vendor_boot+dtbo）一起刷使归因不可能，
下一轮必须单变量隔离（§3）。

可能链（按优先级）：

1. **ABL 单 DTB 选板失败**：我们的 DTB 无 qcom,msm-id/board-id，
   vendor_boot DTB 区为单 DTB（原厂为 11 base 拼接 + RTIC 段）。
   ABL 若按 msm-id/board-id 选板，单 DTB 无 ID 可能被拒或选空。
2. **空 overlay dtbo 被拒**：dtbo[39] 换 271 B 空 FDT，ABL/libufdt
   可能因 overlay 无 fragment/target 拒绝整表或该条目。
3. **AVB footer/校验**：boot trimmed 无 footer 直接 flash（原厂
   boot 有 896 B vbmeta blob + 64 B footer 在 192 MiB 分区尾；
   trimmed 刷入后分区尾是旧数据）。解锁（orange）下校验强度
   未验证；vbmeta 仍指向原厂 boot hash。vendor_boot/dtbo 为
   同构 footer 版，相对干净，但 digest 与 vbmeta 记录不一致
   是否被拒未知。
4. **内核极早期挂死未到 ramoops 注册**：仍可能（text_offset、
   早期时钟/电源域），但回 fastboot 的形态不支持它为首选。
5. **ramoops 跨重启不保留 / 原厂 pstore 本不工作**：原厂系统
   pstore 自始为空、dmesg 无 ramoops 记录；即使内核写了，
   ABL/原厂内核恢复路径也可能清掉。无 pstore 本轮无定位价值，
   须先验证通道本身（§4）。

## 2. 本轮对照改动（stage09diag，仅 DTB，Image 不变）

DTB 85,122 B，sha256
`435692501801864c114c5fa104c46a93b180f2969d8cbc41a77709ca67a34a78`
（panel DTB 84,880 B +242 B；增量编译 DTC 通过，Image 沿用
panel 版 46,131,712 B `467e5f9b…92aa`，boot 镜像不变）。

- `qcom,msm-id = <415 0x20001>, <456 0x20001>, <501 0x20001>`：
  原厂 lahaina-v2.1.dtsi 逐字；实机 dtb_idx=0 阶段 4 对应
  Lahaina V2.1 base。证据强，ABL 是否需要未验证。
- `qcom,board-id = <0x10008 0>`、`xiaomi,board-id = <0x7 0>`：
  原厂 odin-sm8350-overlay.dts 逐字。
- uart2（serial@98c000，qcom,geni-debug-uart）status=okay +
  aliases serial0 + chosen stdout-path="serial0:115200n8"：
  与 vendor_boot cmdline 已有 earlycon=qcom_geni,0x0098c000
  对齐；sm8350-mtp/hdk 同用法。零售板物理引出未验证，
  无串口线时仅保证 console 注册路径完整。
- ramoops 参数复核：同 0xB0000000/4 MiB 内重分
  record 1 MiB + console 2 MiB + pmsg 1 MiB（原厂 record=0，
  此为标注偏离，为让 oops 落 dmesg-ramoops-*）；ftrace 仍 0。
  CONFIG_PSTORE* 全 =y、SERIAL_QCOM_GENI(_CONSOLE)=y 已在
  fragment；CONFIG_CMDLINE 的 ramoops_memreserve=4M 为 5.4
  hack，7.3 靠 DT 节点，该参数无害保留。

打包（结构校验随脚本，哈希入 checksums/stage09.sha256）：

| 文件 | 大小 (B) | sha256 |
|---|---|---|
| vendor_boot-odin-7.3dtb-stage09diag-nomodules-avbfooter-96MiB-experimental-untested.img（推荐） | 100,663,296 | `067a0732d9514b6630dd32c2c58807f5b1b44d9183fc274a355f0f378914003c` |
| vendor_boot stage09diag nomodules trimmed / +footer | 94,208 / 94,912 | `e9be5e0d…af30` / `0b30d67b…9de1` |
| vendor_boot stage09diag stockramdisk trimmed / +footer | 1,925,120 / 1,925,824 | `b6845179…ff48` / `416c206f…e3452` |
| dtbo-odin-emptyoverlay39-stage09diag-avbfooter-16MiB-experimental-untested.img | 16,777,216 | `d3393c5f…6883`（与 panel 版逐字节相同） |

## 3. 下一轮单变量隔离顺序（不要三变量一起）

每步之间恢复原厂并确认能进系统；boot 永不 flash。

1. **CONTROL**：原厂 vendor_boot/dtbo 不动，
   `fastboot boot` CONTROL trimmed（原厂 kernel 重打包）。
   黑/回 fastboot → 打包尾部或 fastboot boot 方式问题，停。
   进 MIUI → 管线通。
2. **只换 vendor_boot/dtbo、配原厂 boot**：flash stage09diag
   vendor_boot（96 MiB 版）+ 空 overlay dtbo，boot 分区保持
   原厂，直接重启。预期原厂 5.4 配我们 DTB 大概率起不来，
   看的是形态：回 fastboot = ABL 拒 DTB/dtbo（嫌疑 1/2/3）；
   黑屏/卡 logo = ABL 已交棒、5.4 内核早期死（ABL 接受）。
   随后刷回原厂 vendor_boot/dtbo 恢复。
   - 若回 fastboot：再拆——只 flash 空 overlay dtbo（原厂
     vendor_boot）重启，隔离 dtbo；只 flash stage09diag
     vendor_boot（原厂 dtbo，overlay 叠加本地已证失败，
     仅看 ABL 形态）重启，隔离 vendor_boot。
3. **最后 boot**：vendor_boot/dtbo 保持 stage09diag 组合
   （步骤 2 证明 ABL 接受后），`fastboot boot` panel boot
   trimmed；黑屏再测 trimmed+avbfooter 版隔离 footer。
   回 fastboot = boot 侧 ABL 拒绝（footer/校验优先）；
   黑屏有震动 = 内核早期；logo/adb/pstore 任一出现即前进。

每步回传：fastboot 完整输出、current-slot、
slot-retry-count:a、slot-successful:a、震动/logo/等待时长、
恢复后 pstore 列表。序列号遮掉。

## 4. 原厂系统只读命令：先验证 pstore 通道本身

原系统 root 终端执行（只读，不写分区）：

```
uname -r
getprop ro.boot.slot_suffix
cat /proc/cmdline
ls -la /sys/fs/pstore/ 2>&1
mount | grep -i pstore
dmesg | grep -iE 'ramoops|pstore|reserved.*b0000000'
ls /sys/bus/platform/devices/ | grep -iE 'ramoops|pstore'
cat /proc/iomem | grep -iE 'ramoops|reserved'
ls -l /dev/pmsg0 2>&1
getprop | grep -iE 'boot.*(dtb|dtbo|vbmeta|verified)'
```

判读：dmesg 有 ramoops 注册行 + /sys/fs/pstore 已挂载而为空 =
通道活着、只是没崩溃记录（或跨重启被清）；无注册行 =
原厂 pstore 本不工作，后续无 pstore 一律不作定位证据，
改靠症状形态 + adb 枚举。不要为验证而主动 panic（echo c >
/proc/sysrq-trigger）——那是写操作，须单独确认后再议。
