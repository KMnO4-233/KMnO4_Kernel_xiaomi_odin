# KMnO4-Kernel 项目状态

更新：2026-12-24（阶段 5b 分支预制完成时）

## 当前阶段

- 阶段 0 可行性评估：已完成（docs/FEASIBILITY-2026-12-23.md）。
- **阶段 1 环境与源码基线：已完成**（commit 1bc60f3）。
- **阶段 2 硬件与原厂系统分析：已完成**（docs/stage02-firmware-analysis.md §8
  补完记录 + docs/backup-recovery.md + handoffs/HANDOFF-stage02-MUSE.md）。
  用户知情批准后完成固件下载只读解析与 defconfig 验证；
  未运行固件内二进制/刷机脚本，未解 super，未刷机、未接触实机。
- **阶段 3 首个可编译里程碑：已完成**（docs/stage03-build.md +
  handoffs/HANDOFF-stage03-MUSE.md）。研究轨 7.3.10 odin DTS 骨架 +
  config fragment + Image/DTB 编译成功（41,785,856 B / 69,737 B）；
  保底轨 5.4 QGKI Image 编译成功（38,466,048 B，AOSP clang-r416183，
  未关 LTO/CFI/SCS）。两轨均未验证启动，未打包、未刷机。
- **阶段 4 保底轨可打包里程碑：已完成**（docs/stage04-packaging.md +
  handoffs/HANDOFF-stage04-MUSE.md）。5.4 modules 99 个 .ko 编译成功
  并与原厂 vendor_boot 对照（一阶段 45 个为 boot-gki 模块集、
  QGKI 内核中 =y 内建）；BakaSU Manual Hook 集成编译成功
  （Image 38,597,120 B）；两个 boot.img 打包并结构检查通过，
  产物在 release/（5.4 BakaSU 版 sha256 c07f833f…；
  7.3.10 实验版 sha256 a4d24764…，experimental-untested）；
  odin 外设证据表 35 项（低12/中9/高8/极高6）。
  实机测试指南 docs/flashing-guide-v1.md 已交付用户执行，
  顺序先 5.4 后 7.3.10，均未验证启动。

## 实机情况（用户 2026-12-23 确认，截图核对）

- Xiaomi MIX 4（odin），认证型号 2106118C，硬件版本 V1，12 GB RAM + 512 GB 存储。
- Snapdragon 888 Plus，最高 3.0 GHz（截图显示；频率表本身未核对）。
- 系统：MIUI 12.5.12 稳定版 `12.5.12.0(RKMCNXM)`，Android 11，
  安全补丁 2021-10-01，基带 `4.3-39.1181.52-1019_1940_6915a5eed4`。
- 原厂内核：`5.4.86-qgki-gf9d99a97a122`（与厂商源码 5.4.86 + odin_QGKI.config
  的 `CONFIG_LOCALVERSION="-qgki"` 对应，静态证据见 stage01-analysis.md）。
- Bootloader：已解锁。
- 用途：备用机，用户表示可放心折腾；**但刷写前仍须先备份并取得明确授权**
  （任务书第十五章），阶段 1 未接触设备。
- 未记录任何 IMEI/序列号。

## 基线 commit（详见 source-baseline.md）

- 上游 Linux v7.3.10：`ea5adf2e9e933a41805de530979d773340ee0cc0`（2.1 GB）
- ACK android-mainline：`2b61eb911346e930d0453e4b405b52f6c17df1f1`（滚动分支，
  Makefile 7.3.0，向 7.4 演进；非冻结 GKI）
- 小米 odin-r-oss：`f82406097ede3943a96c08b95bd1f5b5149ee0f0`（5.4.86 QGKI，1.4 GB）
- BakaSU：`ed005f8dd0eef218ec2b8b7f06a22004797a9c09`（44 MB）
- kernel_devicetree odin-r-oss：`c140e6d34a36ff66ba44fc52760372f165707880`（31 MiB，阶段 2）
- vendor_qcom_opensource_wlan odin-r-oss：`21ca00785c23e6db76c7d63de06e75cbf6b6061b`（135 MiB，阶段 2）

## 本机环境（实测）

4 核、内存约 7.8 GiB、磁盘可用约 149 GB；clang 23.1.8、gcc 13.3.0、git 2.43.0；
无 aarch64-linux-gnu-gcc（拟用 clang --target 交叉，未验证）；
无 mkbootimg/unpack_bootimg（阶段 2/6 需从 AOSP 获取或自备）。

## 关键发现（阶段 1）

1. odin 原厂是**高通 QGKI**（ACK 5.4 GKI 核心 + vendor 模块 + QGKI fragment），
   不是纯非 GKI；修正阶段 0 的说法。boot header 版本在源码构建配置中声明为 3，
   实机固件实际结构待阶段 2 实测。
2. 小米内核仓库**不含设备树**（无 lahaina/odin DTS），DTS 在独立的
   kernel_devicetree 仓库；WLAN qcacld 也不在本仓库。两者阶段 2 补齐。
3. 上游 7.3.10 有 SM8350 骨架支持（sm8350.dtsi、gcc/gpucc/videocc-sm8350、
   pinctrl-sm8350、interconnect、freedreno A660），无 odin 板级 DTS，
   camera/audio/wlan 无 sm8350 上游支持。
4. 原厂已启用 pstore/ramoops（PSTORE/RAM/CONSOLE/PMSG + `ramoops_memreserve=4M`），
   阶段 2 闭环：DT 无 ramoops 节点，地址写死 0xB0000000/4 MiB（console/pmsg 各 2 MiB），
   与 reserved-memory 固定区不重叠（静态）；实机读回未验证。
5. 四套固件 URL 均可达（HEAD 200）；Android 11 固件已下载校验
   （6,459,711,181 B，SHA256 见 checksums/sources.sha256），其余未下载。

## 关键发现（阶段 2）

1. odin 为 overlay DTBO（dtbo[39]，board-id 0x10008 / xiaomi,board-id 7）；
   固件 dtb 为 11 个 base DTB 拼接，Lahaina/LahainaP v2/v2.1 GPU 顶档
   840 MHz（部分 bin 900 MHz）、v1 为 710 MHz，710 vs 840 张力已闭环
   （仓库 Makefile 默认单 v1 base 与出厂多 base 打包不一致）。
2. DT 无 CPU OPP/频率表（cpufreq-hw 硬件 LUT）；888 Plus 差异须实机核对。
3. WLAN 为 qcacld-3.0 5.1 代 + QCA6490，经 CNSS2 注册（本体不在 WLAN 仓库）。
4. BakaSU：5.4 QGKI 用 Manual Hook 有官方依据；7.3 超出官方上限 6.18，
   SUSFS/Tracepoint 对 7.3 基本不可用（详见 stage02 文档 §5）。

## 阻塞与风险

- 无冻结的 android*-7.3 ACK/GKI 分支（预计 2027-05）；7.3 研究轨只能基于
  上游 stable + 按需 cherry-pick ACK 补丁，KMI 兼容无从谈起（自维护）。
- techpack（1,531 文件）+ 小米设备驱动向 7.3 移植是最大工作量与不确定性，
  闭源 HAL 依赖旧内核接口，全功能不承诺（见阶段 0 评估）。
- 固件结构已实测：boot/vendor_boot 均 header v3、独立 vendor_boot 分区存在、
  无独立 recovery 分区、A/B 双槽；备份清单已定案（docs/backup-recovery.md），
  刷写前仍须用户单独授权并先做实机备份。
- BakaSU 指南已只读抓取（未执行其脚本）；与 7.3 兼容性未验证（超出官方上限）。

- **阶段 5 v1 黑屏诊断：已完成（本机）**（docs/stage05-diagnosis.md）。
  用户实测两个 v1 镜像 fastboot boot 均黑屏（无 logo、有震动，
  重启两次恢复原系统，pstore 无日志）。逐字段对比：header 与原厂
  无差异，唯一结构差异是 v1 缺原厂 AVB hash footer（vbmeta blob
  896 B + AVBf footer），且 192 MiB 全填充对 fastboot boot 是额外
  变量；原厂 kernel 无 appended DTB，大小差方向为工具链
  （原厂 clang 11.0.2 vs 我们 12.0.4）/INIT_STACK_ALL_ZERO/小米
  闭源特性。v2 对照组 6 个镜像已打包校验（CONTROL 原厂重打包
  trimmed、5.4 nobakasu/bakasu trimmed、bakasu trimmed+footer、
  bakasu 192MiB 同构 footer、7.3 trimmed），哈希
  checksums/stage05.sha256，测试顺序见 flashing-guide v2 增补。

- **阶段 5b 分支预制：已完成（本机）**（docs/stage05b-branch-prep.md，
  哈希 checksums/stage05b.sha256）。两个分支的下一步镜像已预制，
  均未验证启动、禁止 flash：(1) CONTROL trimmed+AVB footer
  （67,658,688 B）与 CONTROL 192MiB+AVB footer（201,326,592 B，
  除极简 vbmeta blob/随机 salt 外与原厂逐字节一致，diff 330 B
  全在 blob 内），补上原 v2 只有 bakasu footer 版的实验缺口；
  (2) 原厂工具链 clang-r383902b1（AOSP 官方
  platform/prebuilts/clang/host/linux-x86 @ android11-qpr3-release
  7e2d7f3e，clang 11.0.2 build 6877366，与原厂 kernel 编译器串
  逐字一致）重编 5.4 nobakasu（pristine 源码副本，无 BakaSU
  钩子；Image 38,531,584 B），打包 trimmed 无 footer
  （58,736,640 B），与 v2 nobakasu trimmed 仅工具链不同。

- **阶段 5c 后继分支预制：已完成（本机）**（docs/stage05c-branch-prep.md，
  哈希 checksums/stage05c.sha256）。(1) clang11+BakaSU trimmed
  镜像已编译打包（58,933,248 B，未验证启动、禁止 flash）：
  nobakasu clang12 黑/clang11 通时直接测，不用等编译；
  config 对 clang12 bakasu 仅工具链三项、对 nobakasu clang11
  仅 KSU 块。(2) BakaSU 管理器已溯源：锁定 commit ed005f8d
  （内核版本 35350/UAPI 7）无精确对应 release，官方首个/最新
  release v1.0.0 管理器 35341（落后 9 commit、同 UAPI 代际）
  已从官方 GitHub 下载到 release/（不入 git），bakasu 版启动
  成功后装它验证。(3) INIT_STACK 配置分支只分析未编译：
  41 项 IKCONFIG diff 中可调 6 项，单变量 fragment 已备
  configs/odin-5.4-init-stack-all-zero.fragment，顺序
  INIT_STACK_ALL_ZERO → RELR=n → 最小组合。

## 下一步

用户按 v2 增补顺序实机对照测试（CONTROL 先行），据回传判定
footer/大小/内核/BakaSU 哪个变量；分支镜像已预制
（stage05b §3 判定表）：CONTROL 黑→测 CONTROL footer 两版；
CONTROL 通、nobakasu 黑→测 clang11 nobakasu trimmed。
研究轨 DTS 补节点在 5.4 管线打通后。
刷写由用户执行，实验镜像禁止 flash。
