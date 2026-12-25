# 交接包：阶段 1（环境与源码基线）— Muse

## 1. 项目 / 阶段 / 负责人 / 日期

KMnO4-Kernel（Xiaomi MIX 4 odin，SM8350-AC，Linux 7.3 GKI 研究）；
阶段 1；负责人 Muse；完成日期 2026-12-23。
本阶段只做调查：未编译、未刷机、未接触实机、未下载固件全量。

实机背景（用户确认）：MIX 4 认证型号 2106118C，12GB+512GB，硬件 V1，
MIUI 12.5.12.0(RKMCNXM) / Android 11，安全补丁 2021-10-01，
基带 4.3-39.1181.52-1019_1940_6915a5eed4，原厂内核 5.4.86-qgki-gf9d99a97a122，
Bootloader 已解锁，备用机可折腾；刷写前仍须备份 + 明确授权。

## 2. 本阶段目标与实际完成情况

目标（任务书阶段 1）：检查构建环境；获取小米 odin 官方源码；
获取并核实 Linux 7.3/ACK 基线；固件清单与可达性。验收：commit/版本/工具链可追踪。

完成情况：**阶段 1 完成**，两项明确未做（见 §8）：
固件只做 HEAD 核查未下载（按任务范围）；defconfig 轻量验证未执行（执行风险检查）。

## 3. 修改/新增文件清单

- `README.md`、`.gitignore`：项目入口与大文件排除规则。
- `docs/PROJECT_STATUS.md`：阶段状态、实机参数、阻塞。
- `docs/source-baseline.md`：四份源码基线、ACK 与 7.3 关系、固件 HEAD 核查表。
- `docs/stage01-analysis.md`：odin 5.4 QGKI 分析、上游 7.3.10 SM8350 支持清单、BakaSU 静态证据。
- `docs/DECISIONS.md`：D1–D6 决策 + 待用户确认清单。
- `docs/handoffs/HANDOFF-stage01-MUSE.md`：本文件。
- `checksums/sources.sha256`：说明文件（本阶段无下载文件可校验）。
- 目录骨架：docs/ kernel/{upstream,ack,device} device/xiaomi/odin
  vendor/{odin-android11,odin-android13,odin-android14,xuanyuan-android16-research}
  configs/ patches/ scripts/ build/ logs/ checksums/。
- 源码克隆（不入 git）：kernel/upstream/linux-7.3.10（2.1 GB）、
  kernel/device/xiaomi-odin-5.4（1.4 GB）、kernel/bakasu（44 MB）、
  kernel/ack/common-android-mainline-sparse（16 MB，sparse）。

## 4. Git 信息

本仓库为阶段 1 新建的本地仓库（无远程）。首个 commit 见仓库 `git log`
（提交时在本文件定稿之后，commit ID 由负责人在阶段报告中给出；
接手者以 `git log -1` 实测为准，不要只信文档）。
作者配置为 Muse / Muse@local（本机无用户 git 身份，用户可改）。

各源码基线 commit：
- linux v7.3.10：ea5adf2e9e933a41805de530979d773340ee0cc0
  （tag 对象 b91e0e378a9a4fe3738e381f1c0a64422ac64cd3）
- ACK android-mainline：2b61eb911346e930d0453e4b405b52f6c17df1f1
- odin-r-oss：f82406097ede3943a96c08b95bd1f5b5149ee0f0
- BakaSU：ed005f8dd0eef218ec2b8b7f06a22004797a9c09

## 5. 执行命令与关键输出（摘要）

- `git clone --depth 1 --branch v7.3.10 https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git kernel/upstream/linux-7.3.10` → 成功，Makefile 7.3.10。
- `git clone --depth 1 --branch odin-r-oss https://github.com/MiCode/Xiaomi_Kernel_OpenSource.git kernel/device/xiaomi-odin-5.4` → 成功，Makefile 5.4.86。
- `git clone --depth 1 https://github.com/Baka-SU/BakaSU.git kernel/bakasu` → 成功。
- `git clone --depth 1 --branch android-mainline --filter=blob:none --sparse https://android.googlesource.com/kernel/common ...` → 成功，Makefile 7.3.0。
- `git ls-remote` ACK 三分支、固件 URL HEAD 核查（4 套均 HTTP 200，大小见 source-baseline.md）。
- 环境：4 核 / 7.8 GiB / 磁盘可用 ~149 GB / clang 23.1.8 / gcc 13.3.0 / git 2.43.0；
  无 aarch64 gcc、无 mkbootimg。克隆日志在 logs/clone-*.log（不入 git）。

## 6. 编译/测试结果

未执行（阶段 1 不要求全量编译）。可选的 defconfig 轻量验证也未执行：
克隆内容触发执行风险检查，未获用户明确同意前不运行源码树构建系统。
所有结论均为静态分析，已在文档中标注证据路径。

## 7. 已确认技术结论（证据见 stage01-analysis.md / source-baseline.md）

1. odin 原厂 = 高通 QGKI（ACK 5.4 GKI + vendor 模块 + QGKI fragment），
   `-qgki` 来自 odin_QGKI.config 的 CONFIG_LOCALVERSION；GKI_VERSION=LTS_5.4.86。
2. 小米内核仓库无设备树、无 qcacld；DTS 在 kernel_devicetree 独立仓库（未克隆）。
3. 上游 7.3.10 有 SM8350 骨架（sm8350.dtsi、gcc/gpucc/videocc、pinctrl、
   interconnect、freedreno A660），无 odin DTS，camera/audio/wlan 无 sm8350 支持。
4. 原厂 pstore/ramoops 已启用（4M 预留命令），物理布局未核实。
5. android-mainline 为滚动分支，非冻结 7.3 GKI；a18-7.3 预计 2027-05。
6. 首个实机基准改对齐 Android 11 固件（DECISIONS D3），13/14 后续对比。

## 8. 未完成 / 已知问题 / 风险

- 固件未下载（Android 11 约 6.0 GiB，待用户同意）；boot/vendor_boot 实际结构未实测。
- kernel_devicetree、wlan 仓库未克隆，SM8350-AC 频率/OPP/热管理节点未核对。
- defconfig/编译验证未做（执行风险检查，待用户同意运行构建系统）。
- BakaSU 指南抓取未通过安全检查，未执行其任何步骤；与 7.3 兼容性未验证。
- techpack 1,531 文件 + 小米驱动移植为最大风险；闭源 HAL 全功能不承诺。

## 9. 不应随意修改的文件/接口

- `docs/开发任务书_v1.3.txt`：任务书原件，只读。
- 已记录的基线 commit 与实机参数：如需更正，追加说明，不要静默改写历史结论。
- .gitignore 的大文件排除：放宽前先确认不会把固件/克隆/签名 URL 入库。

## 10. 下一阶段唯一任务范围（阶段 2：硬件与原厂系统分析）

输入：本交接包 + PROJECT_STATUS + DECISIONS 待确认清单（先取得用户对
固件下载与构建系统运行的同意，再动手）。

任务：
1. 克隆 MiCode/kernel_devicetree（odin-r-oss）与 vendor_qcom_opensource_wlan，
   记录 commit；分析 odin DTS/DTBO 组织、SM8350-AC 频率/OPP/热节点、
   ramoops reserved-memory 布局。
2. 下载 Android 11 固件 V12.5.12.0.RKMCNXM（约 6.0 GiB），记录 SHA256；
   解析 boot/vendor_boot/dtbo/vbmeta 实际结构（是否存在独立 vendor_boot、
   header 版本、ramdisk 与模块放置、分区大小）——阶段 2 首要问题。
3. 形成硬件适配报告与 Android 11 基准的启动组件清单；
   13/14 固件暂不下载，只保留 HEAD 核查记录作对比入口。

实机备份/救砖清单草案要点（刷写前必须定案 + 明确授权；分区以固件实测为准，
下列为待确认项，不得当作已确认分区表）：
- 保留官方 Android 11 完整固件包（fastboot 线刷包）作为最终救砖手段，
  并确认线刷工具/驱动在用户电脑可用【待确认】。
- 备份当前 boot、vendor_boot（如存在）、dtbo、vbmeta、recovery（如存在）
  等启动相关分区镜像及当前槽位信息【分区清单待固件解析后确认】。
- 记录当前系统版本、基带版本、Bootloader 状态（已解锁）与备份文件 SHA256。
- 明确恢复路径：fastboot 刷回原厂镜像的命令顺序与验证方法，
  在首次刷写前先演练"刷回原厂 boot 并正常启动"。
- 数据备份：备用机也先确认无重要数据，或完成用户数据备份。

验收条件：新克隆 commit 可追踪；固件 SHA256 入 checksums/；
boot/vendor_boot 结构有实测证据（工具输出摘要）；硬件报告引用具体 DTS 路径；
备份清单经用户确认。阶段完成即停，生成 HANDOFF-stage02 交接包。

## 11. 外部来源清单

见 source-baseline.md 基线表与固件表（签名 URL 不记录，固件以版本+文件名标识，
下载时需用户重新提供或使用任务书原件中的链接）。
