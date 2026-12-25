# 实机测试指南 v1：先 5.4，后 7.3.10（实验版）

日期：2026-12-23。适用实机：Xiaomi MIX 4（odin）12+512、MIUI
12.5.12.0(RKMCNXM) / Android 11、Bootloader 已解锁、有 root、
当前槽位 **_a**（用户 root 终端实测）、有电脑 adb/fastboot 环境。
**两个镜像均未验证启动，不保证可刷/可启动。刷写由用户执行；
先做完 §1 备份再动任何镜像。**

产物（`release/` 目录，不入 git；大小均为 201,326,592 B = 192 MiB
boot 分区容量，header v3 + 原厂 ramdisk 原样复用，vendor_boot/dtbo/
vbmeta 不动）：

| 顺序 | 文件 | 内核 | SHA256 |
|---|---|---|---|
| 1 | `boot-odin-5.4-qgki-bakasu-v1.img` | 自编译 5.4.86-qgki + BakaSU Manual Hook | `c07f833fbb5a2f160e88026f63fd91dda1d2f73ed13c4d80b4fa033b338ba463` |
| 2 | `boot-odin-7.3.10-experimental-untested-v1.img` | 自编译 7.3.10-KMnO4-odin，DTS 仅骨架 | `a4d24764169130d076bff091129864ae7e0f426eb3be146b6274b392321def6b` |

下载后先在电脑上校验：`sha256sum boot-odin-*.img`，与上表一致再继续。

预期先说清：
- **5.4 版**：与原厂同基线、同配置生成流程，预期能进系统；但自编译
  Image 比原厂小约 8.9 MB（原因未深究）、版本串无 `-g<hash>` 后缀、
  BakaSU 运行时行为与管理器兼容性未验证。注意：ramdisk 是原厂未修改版，
  若你现在的 root 是 Magisk 改 boot 实现的，临时启动这个镜像时
  Magisk root 会暂时消失（重启回原 boot 即恢复），BakaSU 需其管理器
  才能用（兼容性未验证，不要为此先装来历不明的 APK）。
- **7.3.10 实验版**：vendor 模块与 7.3 不兼容（vermagic/KMI 完全不同）、
  DTS 只有骨架无外设驱动，**大概率无法进入 Android**，可能卡 logo、
  黑屏或重启回 fastboot/recovery。测试价值只在验证启动链与
  pstore/ramoops 是否留痕。**只用 `fastboot boot` 临时启动，不要 flash。**

## 1. 前置备份（root 终端，必做）

实机当前槽位已确认 `_a`，但执行前仍先复核（防呆：槽位变了就停下，
把下面所有 `_a` 换成实际槽位再执行）：

```sh
su
getprop ro.boot.slot_suffix        # 应输出 _a
uname -r                            # 应为 5.4.86-qgki-gf9d99a97a122
ls -l /dev/block/by-name/ | grep -E 'boot|dtbo|vbmeta|vendor_boot|persist|modemst|fsg'
```

确认无误后备份当前槽位关键分区到 /sdcard（只读源分区、输出到文件；
`dd` 的 `if=` 是分区、`of=` 是文件，千万别写反）：

```sh
mkdir -p /sdcard/kmno4-backup
for p in boot_a vendor_boot_a dtbo_a vbmeta_a vbmeta_system_a persist persistbak; do
  dd if=/dev/block/by-name/$p of=/sdcard/kmno4-backup/$p.img bs=1048576
done
ls -l /dev/block/by-name/ | grep -E 'modemst|fsg'   # 存在才备份下面两行
for p in modemst1 modemst2 fsg; do
  [ -e /dev/block/by-name/$p ] && dd if=/dev/block/by-name/$p of=/sdcard/kmno4-backup/$p.img bs=1048576
done
cd /sdcard/kmno4-backup && sha256sum *.img | tee SHA256SUMS.txt && ls -lh
```

说明：
- `boot_a.img` 应为 192 MiB、`vendor_boot_a.img` 96 MiB、`dtbo_a.img`
  24 MiB、vbmeta 128 KiB、persist/persistbak 各 64 MiB，大小对不上就停下核对。
- 你有 root，`boot_a` 很可能已被现有 root 方案修改，其哈希**不必**与
  官方固件 boot.img 一致；这份备份是你当前可启动状态的恢复点，比官方包更重要。
- persist/EFS（modemst/fsg）官方线刷包不含，丢了不可恢复，必须备份。
- 把备份拉到电脑留一份：`adb pull /sdcard/kmno4-backup ./kmno4-backup`
  （电脑端执行），并确认 SHA256SUMS.txt 里哈希与手机上一致。
- 手机电量保持 50% 以上；确认机内无重要数据（备用机也确认一次）。

顺带回传几个只读核查结果（帮助判断 pstore，见 §5）：

```sh
cat /proc/cmdline
ls -la /sys/fs/pstore/ ; mount | grep pstore
dmesg | grep -iE 'ramoops|pstore|msm_reserve|msm_register'
cat /proc/iomem | grep -i ramoops
ls /sys/bus/platform/devices/ | grep -i ramoops
```

## 2. 第一步：5.4 版临时启动（优先 fastboot boot）

`fastboot boot <img>` 是把镜像下载到内存临时启动，**不写任何分区**，
重启即回到原系统，是风险最低的验证方式；`fastboot flash boot_a <img>`
是写入 boot_a 分区、长期生效，出问题需刷回备份。先用前者。
注意：临时启动时 vendor_boot/dtbo 仍用分区里的原厂版本，这正是我们
要的组合（只换 boot 内核+ramdisk）。个别设备/BL 可能不支持
`fastboot boot` 或行为异常（待确认）；若命令直接报错且手机无反应，
不要反复重试，转 §3 的 flash 路径前先把报错回传。

```sh
# 电脑端，手机进 fastboot 模式（关机后音量下+电源，或 adb reboot bootloader）
fastboot devices
fastboot getvar current-slot        # 应为 a
fastboot boot boot-odin-5.4-qgki-bakasu-v1.img
```

观察：是否过 logo、是否进 MIUI、触控/显示/Wi-Fi/声音是否正常。
进系统后在终端执行并回传：

```sh
uname -a
cat /proc/cmdline
ls -la /sys/fs/pstore/
dmesg | grep -iE 'ramoops|pstore|ksu|kernelsu' | head -50
```

预期 `uname -r` 为 `5.4.86-qgki`（无 `-gf9d99a97a122` 后缀，
这是自编译与原厂的区别标志，看到它说明新内核确实在跑）。

若卡 logo 超过 5 分钟、循环重启或黑屏：长按电源强制重启。
临时启动不落盘，重启应自动回原系统；若回不去，按 §4 恢复。

## 3. （可选）5.4 版刷入 boot_a

仅在 §2 临时启动成功、且你想长期使用时才做；临时启动失败时不要
用 flash 碰运气，先回传现象。

```sh
fastboot flash boot_a boot-odin-5.4-qgki-bakasu-v1.img
fastboot reboot
```

只刷 boot_a 一个分区；**不要**刷 vendor_boot/dtbo/vbmeta，
不要用官方包里带 lock 的脚本。刷后验证同 §2。

## 4. 失败恢复（由轻到重）

1. 临时启动失败：强制重启即回原系统（未写分区）。
2. 已 flash 且无法启动：进 fastboot，刷回备份：
   `fastboot flash boot_a kmno4-backup/boot_a.img && fastboot reboot`
   （用你 §1 的备份，不是官方包 boot.img——备份含你现有 root 状态）。
3. boot_a 刷回仍异常：确认另一槽位状态后切槽
   `fastboot --set-active=b`（另一槽位系统完整性未确认，切前先回传
   `fastboot getvar all` 中 slot 相关输出，不要盲切）。
4. 以上都无效：官方 Android 11 线刷包整包恢复（禁用带 lock 的变体）；
   EDL 为最后手段。详见 docs/backup-recovery.md。

## 5. 第二步：7.3.10 实验版（5.4 验证通过后再做）

**只临时启动，禁止 flash**（预期进不了系统，刷进去只会增加恢复步骤）：

```sh
fastboot boot boot-odin-7.3.10-experimental-untested-v1.img
```

记录：卡在哪个阶段（logo/黑屏/重启/fastboot/recovery）、大约多久、
有没有任何画面变化。等 3–5 分钟后强制重启回原系统，然后立刻回传：

```sh
ls -la /sys/fs/pstore/
cat /sys/fs/pstore/* 2>/dev/null | head -200
dmesg | grep -iE 'ramoops|pstore'
```

pstore 背景（阶段 4 核对）：实机 dtbo_idx=39（odin overlay）、
dtb_idx=0 对应 vendor_boot dtb 拼接的第 0 个 base
“Lahaina V2.1 SoC”（msm-id revision 0x20001，GPU speed-bin 顶档
840 MHz，部分 bin 900 MHz），与 888 Plus 预期一致，选板无误。
cpu7 最高频 2,995,200 kHz ≈ 3.0 GHz，888 Plus 频率实机确认。
但 `/sys/fs/pstore` 为空、dmesg 无 ramoops 字样：原厂代码
（fs/pstore/ram.c）注册时应打印 `msm_reserve_ramoops_memory`、
`msm_register_ramoops_device`、`ramoops: using 0x…@0xb0000000`，
cmdline 里也有 `ramoops_memreserve=4M`。可能原因（未定论）：
(1) dmesg 环形缓冲已被 Android 冗长日志覆盖，早期打印丢失；
(2) pstore 记录已被用户空间服务读走并清除（正常消费后目录为空，
且无崩溃时本来就可能无记录）；(3) ramoops 注册实际失败。
§1 的只读核查（iomem 是否有 ramoops 保留区、platform device 是否
存在、pstore 是否挂载）可区分 (3) 与 (1)(2)。7.3 实验版若崩溃后
pstore 出现 console 记录，说明 0xB0000000/4MiB 布局跨重启有效，
这是本步最有价值的结果；没有记录也不能直接断定布局错误。

## 6. 回传清单

每步测完回传：(1) 用了哪个文件、fastboot 命令与完整输出；
(2) 是否进系统、卡住阶段与时长；(3) `uname -a` 输出或内核版本截图；
(4) `/sys/fs/pstore` 列表与内容（如有）；(5) dmesg 相关 grep 输出；
(6) 异常现象（发热、重启、功能缺失）。不要回传序列号/IMEI。

---

## v2 增补（2026-12-24）：v1 双黑屏后的对照组测试

v1 两个镜像实测均黑屏（无 Mi logo、有震动、卡黑屏；手动重启一次卡
第一屏，再重启进原系统；pstore 无日志）。诊断见
docs/stage05-diagnosis.md：header 字段与原厂逐字节无差异，唯一结构
差异是 v1 缺原厂的 AVB hash footer（vbmeta blob + AVBf footer），
且 192 MiB 全零填充对 fastboot boot 下载是额外变量。v2 对照组
全部 `fastboot boot` 临时启动、**禁止 flash**，备份要求不变
（§1 未做完先做完）。下载后先 `sha256sum` 与
checksums/stage05.sha256 对照。

测试顺序（一步有结果再下一步，不要跳步连测）：

1. `boot-odin-CONTROL-stockkernel-repack-trimmed-v2-untested.img`
   原厂 kernel+ramdisk 经我们管线重打包（与原厂镜像内容段逐字节
   一致，仅 trimmed 且无 AVB footer）。预期：若管线/trimmed/无
   footer 无问题，应正常进 MIUI（内核版本仍是原厂
   5.4.86-qgki-gf9d99a97a122）。它黑屏 → 问题在打包尾部/fastboot
   boot 方式，跳到第 4 步。
2. `boot-odin-5.4-qgki-nobakasu-trimmed-v2-untested.img`
   自编译 5.4 无 BakaSU。预期进系统，`uname -r` 为 5.4.86-qgki
   （无 -g 后缀）。1 通 2 黑 → 自编译内核本身问题，停下回传。
3. `boot-odin-5.4-qgki-bakasu-trimmed-v2-untested.img`
   加 BakaSU。2 通 3 黑 → BakaSU 变量。注意临时启动时现有
   Magisk root 暂时消失属预期。
4. 仅当第 1 步黑屏时：先
   `boot-odin-5.4-qgki-bakasu-trimmed-avbfooter-v2-untested.img`
   （trimmed + AVB footer 在文件尾），再
   `boot-odin-5.4-qgki-bakasu-avbfooter-v2-untested.img`
   （192 MiB、footer 在分区尾，与原厂同构）。哪个通，哪个变量
   就是病因（footer 缺失 / footer 位置 / 下载大小）。
5. `boot-odin-7.3.10-trimmed-experimental-v2-untested.img`
   最后测，预期仍进不了 Android，只记录症状与 v1 是否有变化
   （logo/震动/重启行为），禁止 flash。

每步观察与回传清单（缺一不可，决定下一步分流）：
- 电脑端 fastboot 完整输出（命令、Sending/Writing/Booting 行、
  OKAY/FAILED、耗时）；另回传一次
  `fastboot getvar max-download-size` 与 `fastboot getvar current-slot`。
- 手机现象：震动次数与时机、有无 Mi logo、黑屏/卡 logo/自动重启，
  等待时长（黑屏至少等 3 分钟再手动重启，记录实际等待）。
- 恢复过程：手动重启几次进原系统、中间是否卡第一屏。
- 进原系统后立刻回传：`getprop ro.boot.slot_suffix`（确认仍 _a）、
  `ls -la /sys/fs/pstore/`、如能进 fastboot 再补
  `fastboot getvar slot-retry-count:a` 与 `slot-successful:a`
  （判断失败启动是否动了 A/B 计数）。不要回传序列号/IMEI。

恢复步骤不变：临时启动不写分区，强制重启应回原系统；回不去按
§4 由轻到重处理。任何一步出现与预期不符的现象，先回传再继续，
不要自行改刷 flash 碰运气。
