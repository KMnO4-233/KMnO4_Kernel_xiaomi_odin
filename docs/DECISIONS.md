# 决策记录

格式：编号 / 日期 / 决策 / 理由 / 状态（已定 / 待用户确认）

## D1（2026-12-23）上游基线选 v7.3.10 stable，而非 v7.3.0

- 理由：7.3.10 是 7.3 稳定线的最新点 release（2026-12-19），含 7.3 发布后的
  安全与 bug 修复；任务书目标是"真实 Linux 7.3 基线"，7.3.x 同属该线，
  版本标识 `7.3.10-KMnO4-odin` 与真实源码一致，不构成伪造。
  固定 tag 可复现，优于跟随滚动分支。
- 状态：已定（如用户要求严格 7.3.0，可切换，成本低）。

## D2（2026-12-23）ACK 只作参考，不作基线

- 理由：android-mainline 是滚动分支（实测 HEAD 2b61eb91 已在合入 v7.4 子系统 tag，
  Makefile 仍为 7.3.0），无冻结 KMI；a18-7.3 认证分支预计 2027-05 才开始。
  以它为基线不可复现。Android 专用补丁需要时按 commit cherry-pick 并记录；
  a18-7.3 出现后重新评估。
- 状态：已定。

## D3（2026-12-23）首个实机验证基准对齐 Android 11 固件（修正任务书默认建议）

- 背景：任务书建议首轮以 Android 14（HyperOS OS1.0.8.0.UKMCNXM）为主基准；
  但用户实机当前就是 MIUI 12.5.12.0(RKMCNXM) / Android 11，
  与任务书 Android 11 固件 V12.5.12.0.RKMCNXM 对应，Bootloader 已解锁，
  且为备用机。
- 决策：首个实机验证基准改为 **Android 11 这套固件**。理由：
  1. 与实机现状一致，备份/恢复直接对回当前系统，救砖路径最短；
  2. 厂商源码 odin-r-oss 本就是 Android R（11）基线，源码与固件同代，
     驱动/模块/DTBO 对照最可靠；
  3. 先升到 Android 14 再验证会引入一次系统大版本变更变量，
     出问题时难以区分是内核还是升级本身。
- Android 13（V14.0.8.0.TKMCNXM）/ Android 14 降为后续对比目标；
  xuanyuan Android 16 仍只是架构研究样本，禁止跨平台复用其 vendor 内容。
- 待确认：实机完整 build 号与固件包是否完全一致（用户截图为
  12.5.12.0(RKMCNXM)，与固件版本对应，细节待核对）；
  Android 11 固件实际 boot/vendor_boot 结构（是否存在独立 vendor_boot、
  header 版本、dtb/dtbo 放置）列为阶段 2 首要问题——源码构建配置声明
  header v3，但必须以固件实测为准。
- 状态：已定（用户确认实机版本后由本阶段记录；如用户想先升级系统再验证，可推翻）。

## D4（2026-12-23）双轨路线维持

- 保底轨：5.4 QGKI 原厂基线 + BakaSU + pstore 核查，先交付可刷成果；
  研究轨：7.3.10 上游基线逐步移植。用户已授权"搞 7.3"，研究轨为长期主线，
  保底轨保证阶段性有可用产物。两轨共用仓库与文档。
- 状态：已定（阶段 0 建议，用户授权搞 7.3 后维持）。

## D5（2026-12-23）源码克隆与固件不入 git

- 理由：体积大（克隆合计约 3.5 GB，固件单套 5.5–12 GiB），且各有上游仓库；
  本仓库只存文档/脚本/配置/补丁，来源与 commit 记录在 source-baseline.md，
  .gitignore 已排除 kernel/ 克隆、vendor/、镜像与日志。
- 状态：已定。

## D6（2026-12-23）BakaSU 源码放 kernel/bakasu/，集成方式待定

- 理由：独立源码树便于审计版本与补丁；集成时以可追踪补丁方式引入，
  不运行其 setup 脚本直至完成安全审查（本阶段指南抓取未通过安全检查）。
- 状态：位置已定；集成方式（手动钩子 / SUSFS）待阶段 5 评估，SUSFS 官方
  支持 5.10+，对 5.4 保底轨与 7.3 研究轨的适用性都未验证。

## D7（2026-12-23）BakaSU 集成方式：保底轨 Manual Hook，研究轨暂缓

- 依据阶段 2 指南核查（docs/stage02-firmware-analysis.md §5）：
  5.4.86 QGKI 用 `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y`，显式排除 Tracepoint；
  SUSFS 不纳入保底轨。7.3.10 超出官方上限 6.18，BakaSU 按未验证移植对待，
  不列入 7.3 首轮目标。集成以锁定 commit 的 submodule/固定引用方式，
  不用指南的远程 setup 脚本。
- 状态：已定（钩子清单子页未抓取，实际改动量待阶段 5 前核查）。

## D8（2026-12-23）ramoops 布局沿用原厂地址为候选，未实机验证前不启用

- 原厂布局：物理 0xB0000000、4 MiB、console/pmsg 各 2 MiB（代码写死 + cmdline），
  与 reserved-memory 固定区静态不重叠。7.3 移植候选沿用此地址，
  但须先实机核对 iomem/pstore 读回与 bootloader 占用，未验证前不照抄启用。
- 状态：候选已定，启用待验证。

## D9（2026-12-23）7.3 odin DTS 先骨架后外设，ramoops 用 DT 节点

- 阶段 3 只加有证据的 model/compatible/chosen/aliases 与
  reserved-memory ramoops（0xB0000000/4MiB 候选，D8 未验证状态不变）；
  外设节点逐项以 stock overlay DT 证据推进，不臆造。
  上游无 ramoops_memreserve 参数，DT 节点为等价机制；
  fragment 中 CMDLINE 字符串仅作原厂对照保留并已警告 inert。
- 状态：已定。

## D10（2026-12-23）保底轨工具链用 AOSP clang-r416183 官方预编译

- 原厂 build.config.common 指定 clang-r416183；从 AOSP
  platform/prebuilts/clang/host/linux-x86 @ 7094e5df 下载 archive，
  SHA256 入 checksums/stage03.sha256，解包于 build/toolchains/ 不入 git。
  5.4 QGKI 配置的 LTO/CFI/SCS 全部保留编译成功，不以关安全机制换编译。
- 状态：已定。

## D11（2026-12-23）boot 打包只换 kernel+原厂 ramdisk，vendor_boot 不重打包

- 阶段 4 对照证实一阶段 45 个模块属 boot-gki 模块集
  （vermagic 无 -qgki），QGKI 内核中同批驱动 =y 内建，
  与原厂 vendor_boot 并存是出厂形态。首版测试只换 boot.img
  （header v3、原厂 ramdisk 原样），vendor_boot/dtbo/vbmeta 不动，
  隔离变量；vendor_boot 重打包待实机回传后再议。
- 状态：已定。

## D12（2026-12-23）实机测试顺序先 5.4 后 7.3.10，均先临时启动

- 用户确认“两个都打包，先5.4后7.3.10”。5.4 版先验证打包管线，
  7.3.10 实验版预期进不了系统、只验启动链/pstore；
  两者均优先 `fastboot boot` 临时启动，7.3 版禁止 flash。
  备份对象为当前槽位 _a（root 终端 dd 备份，见 flashing-guide-v1）。
- 状态：已定（用户确认）。

## 待用户确认清单

1. ~~针对执行风险再次确认~~ 已解决：用户 2026-12-23 知情批准
   “下载固件只读解析并运行 defconfig”，随后表示项目范围内批准的操作继续；
   阶段 2 已补完（刷机仍须单独授权）。
2. GitHub 远程仓库由用户提供，还是继续本地仓库、后续再推送？
3. 备份清单已定案（docs/backup-recovery.md）；实机备份执行方式与
   任何刷写仍须用户明确授权后进行。
