# 阶段 8 实机测试顺序：boot + vendor_boot + dtbo 配套组合

日期：2026-12-26。**全部镜像 experimental-untested，未在实机验证启动，
不声称可刷/可启动。** 本文档是测试顺序与判读表，不构成刷写许可：
vendor_boot/dtbo 只能 `fastboot flash` 写分区、不能临时启动，刷写前
须用户在看过本文备份清单与具体命令后**明确确认**；确认前禁止 flash
任何分区。boot 一律优先 `fastboot boot` 临时启动，不刷 boot 分区。
依据：docs/stage08a-vendor-boot-dtbo.md（vendor_boot/dtbo 打包与分析）、
docs/stage05-diagnosis.md（v1 双黑屏诊断与嫌疑排序）、
docs/backup-recovery.md（备份/救砖定案）、docs/flashing-guide-v1.md
v2 增补（CONTROL 对照组顺序与回传清单）。

## 1. 配套组合表

### 1.1 推荐组合（第一轮只测这一组）

| 分区 | 文件 | 大小 (B) | sha256 | 交付方式 |
|---|---|---|---|---|
| boot（临时启动，不写分区） | `release/boot-odin-7.3.10-stage08-panel-trimmed-experimental-untested.img` | 66,334,720 | `197eb55fc11c98ae5f8b51b337074979a295542527f760f3d157e952f7a93a8e` | `fastboot boot` |
| vendor_boot_a | `release/vendor_boot-odin-7.3dtb-panel-nomodules-avbfooter-96MiB-experimental-untested.img` | 100,663,296 | `42b32265a40679536c28a446294d3504df5f41bc8bab07d3e32766bc2642171c` | flash（须确认） |
| dtbo_a | `release/dtbo-odin-emptyoverlay39-panel-avbfooter-16MiB-experimental-untested.img` | 16,777,216 | `d3393c5f0cf81c402b68a7e5f9004716138991661ba825349efa229c2bce6883`（内容与非 panel 版逐字节相同，仅命名配套） | flash（须确认） |

组合内容说明（如实标注）：

- boot：stage08-panel Image（46,131,712 B，sha256
  `467e5f9bf8d651131c69e923f0af85375d4bb69e8784ca72f5a3076c2a2992aa`；
  stage07 DTS + stage08-B fragment + PM8008 optional-irq + k8 panel/
  mdss + pmic-glink 节点实施）
  + 原厂 boot ramdisk（20,196,053 B，段 sha256
  `85edb62cca035b36b1dc0cb65ae31f4abec821148e9813c69532873e3e803c5f`，
  与原厂 boot.img 内 ramdisk 逐字节一致），header v3 trimmed
  （`scripts/pack_bootimg.py --pad-to 0`）。panel/PM8008 已实施但
  未实机验证（probe/点亮/DSC/背光方向/mdss 模板 rail 均未验），
  黑屏仍在预期内，本轮看启动症状变化与日志通道，不是进系统。
  无 panel 的 stage08b-init 版保留作对照（§1.2）。
- vendor_boot：panel 版 odin DTB（84,880 B，sha256
  `f2d35190661a99e33ebc25c5b861691dd970b143e3e8971ca52ae6aeca28dd71`，
  stage07 DTS + PM8008/panel/mdss/pmic-glink 节点）+ A 版 nomodules ramdisk
  （删 46 个 5.4 .ko、modules.load 等清空、fstab 原样）+ cmdline
  原厂串追加 `earlycon=qcom_geni,0x0098c000 loglevel=8
  ramoops.dump_oops=1`，96 MiB 同构 AVB footer（footer 在分区尾，
  与原厂布局一致）。
- dtbo：58 条目与原厂相同，仅 [39]（odin 选中条目）换成 271 B
  空 overlay，16 MiB 同构 AVB footer（与原厂文件同尺寸）。
  保留原厂 dtbo[39] 与我们的 DTB 叠加在本地模拟已确认整体失败
  （无 `__symbols__`），不要用原厂 dtbo 配我们的 DTB 做第一轮。

### 1.2 对照/备选（第一轮有结果后再分流，不要跳步）

| 用途 | 文件 | 大小 (B) | sha256 |
|---|---|---|---|
| 打包链路对照（§2 步骤 1，先于一切） | `release/boot-odin-CONTROL-stockkernel-repack-trimmed-v2-untested.img` | 67,657,728 | `9312fe288d0699382347c4a7151c67a7e9dc9cd6689101d9ddac548a4e63f644` |
| 无 panel 对照（stage08b-init） | `release/boot-odin-7.3.10-stage08b-init-trimmed-experimental-untested.img` | 64,466,944 | `eff287aa50c14b41ee8d0633bb1d086035c0fb0de1addc0a0165dd2a6de6784c` |
| boot footer 变量对照（stage05 嫌疑①） | `release/boot-odin-7.3.10-stage08-panel-trimmed-avbfooter-experimental-untested.img` | 66,335,680 | `f3746363ddab8045fb9d4d7cedacbf8740b9819fe05a63b459e5445c4108661e` |

boot trimmed+footer 版评估结论：能做且已做。它与 trimmed 版内容段
逐字节相同，仅尾部多 896 B AVB vbmeta blob（algorithm NONE、单
hash 描述符 partition=boot、digest 自洽已验算）+ 64 B AVBf footer
在文件尾；salt 由镜像内容确定性派生（脚本新增
`--deterministic-avb-salt`，重跑逐字节一致；原厂 avbtool 为随机
salt，此差异只影响复现性）。与 vendor_boot 侧同理：boot 是
`fastboot boot` 临时启动，文件尾 footer 是否被 ABL 按文件尾读取
未验证；它隔离的是"footer 有无"这一个变量。192 MiB 同构版
（footer 在分区尾）本轮不做——v1 的 192 MiB 零填充本身是
stage05 嫌疑②，先用 trimmed 两版分流。

其余 stage08 变体（vendor_boot B stockramdisk、vendor_boot/dtbo
trimmed 与 trimmed+footer 版）哈希见 checksums/stage08.sha256，
第一轮不用：trimmed 版刷入后分区尾是旧数据、文件尾 footer 大概率
不被按分区尾读 footer 的 libavb/ABL 找到，不是推荐刷写形态
（stage08a §3）。

### 1.3 结构校验记录（本机，2026-12-26）

boot 两版独立复核通过：magic `ANDROID!`、header v3/1580、
os_version 与原厂相同、cmdline 1536 B 与原厂逐字节相同、reserved
全零、header 页与原厂仅 kernel_size 字段 2 字节不同；kernel 段与
stage08-panel Image 逐字节相同（哈希见 §1.1）、ramdisk 段与原厂
逐字节相同、段间对齐填充全零、content_end=66,334,720；
footer 版 AVBf v1.0（orig=vbmeta_offset=66,334,720、
vbmeta_size=896）、digest=sha256(salt+image[:orig]) 验算匹配
（`scripts/verify_avbfooter.py` 全过）。vendor_boot/dtbo 校验见
stage08a §4。以上只是结构自洽，**不等于 ABL 接受、更不等于能启动**。

## 2. 测试顺序（一步有结果再下一步，不要跳步连测）

### 步骤 0：准备（只读）

- 电脑端对 §1.1/§1.2 四个文件 `sha256sum` 与本文对照，不一致停下。
- 电量充足、数据线可靠；确认机内无重要数据（备用机前提仍须当次确认）。
- fastboot 只读查询并回传：`fastboot getvar current-slot`、
  `fastboot getvar max-download-size`（stage05 遗留待回传项）。
  以下 `_a` 均以 current-slot 实测为 a 为前提；若不是 a，停下回传，
  不要盲目改槽位名继续。

### 步骤 1：先 v2 CONTROL trimmed（打包链路验证，未回传）

`fastboot boot release/boot-odin-CONTROL-stockkernel-repack-trimmed-v2-untested.img`
（临时启动，禁止 flash）。这是 stage05 v2 对照组第一步，至今未回传，
它决定后面所有归因：

- **能进 MIUI**（内核版本仍原厂 5.4.86-qgki-gf9d99a97a122）→
  打包管线 + trimmed + 无 footer 这条路通，stage05 嫌疑①②基本
  排除，可进步骤 2。
- **黑屏（与 v1 同症状）** → 问题在打包尾部/fastboot boot 方式，
  **停下，不要进 vendor_boot 刷写**；按 flashing-guide v2 增补
  第 4 步分流（5.4 bakasu trimmed-avbfooter → 192 MiB 同构版）
  并回传，先定性嫌疑①/②再谈 stage08 组合。

观察与回传按 §4 清单（含 slot-retry-count:a / slot-successful:a）。

### 步骤 2：备份清单（刷写前置，缺一不可）

按 docs/backup-recovery.md §2 执行，本轮具体化为：

- 当前槽位信息（步骤 0 的 getvar 输出留存）。
- _a 槽五分区逐个 dd 备份 + 各自 sha256：`boot_a`、`vendor_boot_a`、
  `dtbo_a`、`vbmeta_a`、`vbmeta_system_a`。实机 root 终端下形如
  `dd if=/dev/block/by-name/boot_a of=<备份目录>/boot_a.img`，
  执行前先 `ls -l /dev/block/by-name/` 核对分区名与指向，不要凭
  记忆写路径。备份文件拉回电脑再算一次 sha256，两边一致才算完成。
- 备份哈希与原厂固件镜像对照（checksums/sources.sha256）：
  boot `72c81e00…a07`、vendor_boot `30f11d47…e82`、
  dtbo `11d5a034…a5`、vbmeta `6d42469c…37d6`、
  vbmeta_system `cd8954be…eb`。不一致须先查明（可能已被改动），
  不要带着未知状态刷。
- **persist / EFS 保留**：本轮不刷、不擦 persist、persistbak、
  modemst1/modemst2、fsg；如工具可读，按 backup-recovery 优先级 2
  一并备份（线刷包不含这些，丢失不可由官方包恢复）。misc/metadata
  顺手备份。
- 另一槽位（_b）boot/vendor_boot/dtbo/vbmeta 是否可启动：只记录
  现状，本轮不切槽、不动 _b，作为恢复路径保留。

备份未完成或哈希对不上 → 不进步骤 3。

### 步骤 3：确认门（刷写授权）

把以下三件事摆给用户确认，得到明确确认后才执行步骤 4：

1. 将 flash 的两个文件与哈希（§1.1 vendor_boot/dtbo 两行）；
2. 目标分区 `vendor_boot_a`、`dtbo_a`（boot 不刷、只临时启动）；
3. 恢复路径（§3）与"刷完不直接重启进原系统"的注意事项（步骤 4）。

### 步骤 4：刷 vendor_boot/dtbo + 临时启动 boot（推荐组合）

确认后逐条执行、逐条看输出（命令为确认对象，执行时以当次确认的
版本为准）：

```
fastboot flash vendor_boot_a release/vendor_boot-odin-7.3dtb-panel-nomodules-avbfooter-96MiB-experimental-untested.img
fastboot flash dtbo_a release/dtbo-odin-emptyoverlay39-panel-avbfooter-16MiB-experimental-untested.img
fastboot boot release/boot-odin-7.3.10-stage08-panel-trimmed-experimental-untested.img
```

注意：

- **刷完 vendor_boot/dtbo 后不要重启进原系统**：原厂 5.4 内核配
  我们的 DTB + 无一阶段模块，大概率起不来且症状无法归因。留在
  fastboot 直接 `fastboot boot` 测组合；要中止就先按 §3 刷回
  原厂 vendor_boot/dtbo 再重启。
- boot 仍只临时启动：即使本轮症状有进展，也不在本轮改刷 boot_a，
  是否 flash boot 是下一轮单独确认的决定。
- 每条命令记录完整输出（Sending/Writing/Booting、OKAY/FAILED、耗时）。

### 步骤 5：症状观察（见 §5 判读表）

黑屏至少等 3 分钟再手动重启，记录实际等待时长；期间电脑端轮询
`adb devices`（及系统 USB 枚举）看有无新设备出现，记录出现时机。
不要在等待中反复按键/插拔干扰归因（强制重启除外，记录次数与时机）。

### 步骤 6：footer 对照（仅当步骤 4/5 为黑屏且与 v1 无区别时）

vendor_boot/dtbo 保持已刷状态，回到 fastboot 后改测
`fastboot boot release/boot-odin-7.3.10-stage08-panel-trimmed-avbfooter-experimental-untested.img`，
其余观察同步骤 5。两版症状有区别 → footer 变量相关（嫌疑①
复活）；无区别 → boot footer 不是当前瓶颈，问题更靠后
（ABL 选 DTB / 内核早期 / init 一阶段）。

### 步骤 7：恢复原厂并取日志（每轮测试结束必做）

按 §3 刷回原厂 vendor_boot_a/dtbo_a、重启进原系统后立刻取
pstore 与槽位状态（§4），再回传全部记录。不要带着实验
vendor_boot/dtbo 日常使用或过夜。

## 3. 恢复路径（由轻到重）

1. **刷回原厂 vendor_boot/dtbo（本轮主恢复路径）**：fastboot 下
   flash 步骤 2 的 dd 备份，或固件包提取镜像
   `vendor/odin-android11/extracted/vendor_boot.img`
   （sha256 `30f11d475009ab9e8d8fe41b9d4acdfbf594c42f009198ad04a74f86d209be82`）
   与 `dtbo.img`
   （sha256 `11d5a03497a376a0550582e4b2f0c173deddfabf290f6364687c9261b17759b5`）
   到 `vendor_boot_a`/`dtbo_a`，刷前核对哈希。boot 分区从未被写，
   无需恢复；vbmeta 未动，无需恢复。
2. 进不了 fastboot 时：强制重启组合键进 fastboot 再走第 1 条；
   记录按键与现象。
3. 切 _b 槽启动（仅当 _b 系统完整且已确认，见 backup-recovery §3；
   切槽前回传 getvar，不要盲切）。
4. 官方线刷包整包恢复（禁止带 lock 的脚本变体；本项目不运行
   固件内脚本，命令逐条确认）。EDL/9008 不作为计划内路径。
5. 出现循环重启、异常发热、无法进 fastboot：立即停止测试，
   先恢复、后回传，不要继续试其他镜像碰运气。

## 4. 回传信息清单（每步缺一不可）

- 电脑端：每条 fastboot 命令原文 + 完整输出（Sending/Writing/
  Booting 行、OKAY/FAILED、耗时）；`getvar current-slot`、
  `getvar max-download-size`；刷写后如能查，`getvar slot-retry-count:a`
  与 `slot-successful:a`。
- 手机现象：震动次数与时机、有无 Mi logo、黑屏/卡 logo/自动重启/
  进系统，等待时长，手动重启次数与中间状态（卡第一屏等）。
- USB/adb：等待期间 `adb devices` 有无枚举、出现/消失时机；
  若 adb 可用，`adb shell uname -a`、`getprop ro.boot.slot_suffix`
  （只读查询，不要在实验系统里改任何东西）。
- 恢复后原系统内：`getprop ro.boot.slot_suffix`（确认仍 _a）、
  `ls -la /sys/fs/pstore/` 及其中文件内容（如有，整份回传）、
  `uname -r`（确认回到原厂内核）。
- 备份记录：五分区备份文件大小与 sha256、与原厂哈希对照结果。
- **不要回传序列号/IMEI**；fastboot 输出里如带序列号请遮掉再发。

## 5. 预期症状与判读

先验预期：panel/PM8008 已实施但从未实机验证，mdss 显示链大概率
未通，**黑屏仍是最可能结果**；本轮价值在症状与 v1 的差异和日志通道
（pstore/adb），不是进 Android。判读（均为静态推断，须实机证伪）：

| 症状 | 可能含义 | 下一步 |
|---|---|---|
| CONTROL 黑屏 | 打包尾部/fastboot boot 方式问题（嫌疑①/②） | 停，按 v2 增补第 4 步分流，不刷 vendor_boot |
| CONTROL 通、组合黑屏无 logo 有震动（同 v1） | ABL 已交棒但早期挂死，或 ABL 在选 DTB/overlay 处失败；logo 缺失说明显示链未起（预期内） | 测 footer 对照（步骤 6）；恢复后查 pstore |
| 出现 Mi logo 后黑屏/卡 logo | ABL 选板与 overlay 已过、内核已跑到显示初始化附近，比 v1 前进 | 记录 logo 停留时长；查 pstore/adb，重点回传 |
| adb 枚举出现（哪怕 unauthorized/offline） | 内核 USB gadget + init 至少部分跑起来，一阶段大概率已过 | 记录时机与状态；只读查询 uname/getprop |
| 自动重启/循环重启 | 内核 panic 或 watchdog；ramoops 若生效，pstore 应有记录 | 数重启间隔；恢复后优先取 pstore |
| pstore 有 console-ramoops/dmesg 记录 | ramoops DT 节点跨重启保留生效，拿到第一份 7.3 内核日志 | 整份回传，这是本轮最有价值产出之一 |
| pstore 仍空 | 挂死在 ramoops 注册前，或保留内存被 ABL/原厂内核清掉，或 record-size 缺失影响 | 与症状组合判读；下一轮考虑 DT ramoops 参数对照 |
| fastboot flash 被拒/FAILED | 分区名/槽位/大小/校验问题 | 原样回传输出，不要换镜像重试，先定性 |

## 6. 未验证项（本轮就是去验证这些，不要预设结论）

- ABL 对单 DTB（无 qcom,msm-id/board-id、无 RTIC 段）的选板行为；
  空 overlay dtbo 的接受度；解锁状态下 AVB 校验强度（嫌疑①）。
- trimmed boot 临时启动在 odin ABL 上的实际行为（CONTROL 未回传，
  一切归因以它为前提）。
- A 版空 modules.load 时一阶段 init 的确切行为；fstab 指向
  super/逻辑分区在 7.3 下的一阶段挂载。
- cmdline 追加项与 ABL 自行追加/改写的合并结果；串口节点 disabled
  下 console/earlycon 是否有输出（本轮无串口线，靠 pstore/adb）。
- ramoops 跨重启保留与 pstore 可读性；7.3 内核在实机上能跑多远。

## 7. 2026-12-26 实机结果与 stage09 隔离顺序（增补）

实机回传：panel 三镜像一起刷（含 boot 直接 flash）后重启进
fastboot，已恢复原系统，仍无 pstore。判读修正：回 fastboot
优先按 ABL 阶段拒绝/回退（单 DTB 无 msm-id/board-id、空
overlay、boot trimmed 无 footer 直接 flash），内核挂死降为
次选；无 pstore 无定位价值（原厂通道未验证）。详见
docs/stage09-panel-fastboot-diagnosis.md。

下一轮单变量隔离（boot 永不 flash，每步间恢复原厂确认进系统）：

1. CONTROL fastboot boot（原厂 vendor_boot/dtbo 不动）。
2. 只 flash stage09diag vendor_boot 96MiB 版
   （`067a0732…003c`，DTB 已补 msm-id/board-id、uart2、
   ramoops record-size）+ 空 overlay dtbo，配原厂 boot 重启，
   只看形态（回 fastboot vs 黑屏）；必要时再拆 dtbo/vendor_boot
   单刷隔离。
3. ABL 接受后再 fastboot boot panel boot trimmed，黑屏测
   +avbfooter 版。

原厂 pstore 通道只读验证命令组见 stage09 文档 §4，先跑它再测。
