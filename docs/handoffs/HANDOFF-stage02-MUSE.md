# 交接包：阶段 2（硬件与原厂系统分析）— Muse

## 1. 项目 / 阶段 / 负责人 / 日期

KMnO4-Kernel（Xiaomi MIX 4 odin，SM8350-AC，Linux 7.3 研究）；
阶段 2；负责人 Muse；2026-12-23。
用户已同意启动阶段 2。未刷机、未接触实机。

## 2. 本阶段目标与实际完成情况

目标：下载 Android 11 固件并解析 boot/vendor_boot/dtbo；补克隆
kernel_devicetree 与 WLAN；defconfig 轻量验证；BakaSU 指南核查；
备份清单定案。

完成情况：**部分完成**。
- 已完成：kernel_devicetree + WLAN 补克隆与静态分析；
  BakaSU 官方指南只读核查。
- 未执行（系统执行风险检查拦截，未绕过）：固件下载解包解析；
  defconfig 运行构建系统。两者需用户针对"处理下载内容可能运行代码"
  的风险再次明确确认后重派。原阶段 2 同意在风险提示前给出，
  不能视为对该风险的知情批准。
- 因此备份分区清单未定案（只有草案），固件 SHA256 无。

## 3. 修改/新增文件清单

- `docs/stage02-firmware-analysis.md`：阶段 2 主报告（状态、结论、未验证项）。
- `docs/PROJECT_STATUS.md`、`docs/DECISIONS.md`（新增 D7/D8，更新待确认清单）。
- `docs/handoffs/HANDOFF-stage02-MUSE.md`：本文件。
- 子任务详细日志（logs/，不入 git）：stage02-devicetree.md、
  stage02-bakasu-guide.md、stage02-defconfig.md（+ blocked.log）。
- 新克隆（不入 git）：kernel/device/kernel_devicetree-odin（31 MiB）、
  kernel/device/vendor_qcom_wlan-odin（135 MiB）。
- 未产生：固件文件、checksums/odin-android11.sha256、scripts/parse_bootimg.py、
  build/ 下 .config（均因拦截）。

## 4. Git 信息

阶段 1 commit `1bc60f3`。阶段 2 文档提交见仓库 git log（接手者实测为准）。
无远程仓库。作者 Muse / Muse@local。

基线 commit 新增：
- kernel_devicetree odin-r-oss：c140e6d34a36ff66ba44fc52760372f165707880
- vendor_qcom_opensource_wlan odin-r-oss：21ca00785c23e6db76c7d63de06e75cbf6b6061b
其余基线见 source-baseline.md / HANDOFF-stage01。

## 5. 执行命令与关键输出（摘要）

- `git clone --depth 1 --branch odin-r-oss` 两仓库（禁用 hooks），成功。
- BakaSU 指南 https://bakasu.org/zh-Hans/guide/build 只读抓取成功，
  未执行其中任何脚本/命令。
- 固件下载、defconfig make：被拦截，未执行（计划命令见 logs/stage02-defconfig.md；
  固件目标文件 odin_images_V12.5.12.0.RKMCNXM_..._0d71adc934.tgz 约 6.0 GiB，
  签名 URL 只在任务书原件，未抄入任何文档/日志）。
- 工具链：gcc 13.3.0、clang 23.1.8、GNU Make 4.3。

## 6. 编译/测试结果

未执行。defconfig 两项被拦截；无 .config、无编译、无实机测试。
所有结论为静态分析，证据路径见 stage02 文档与子任务日志。

## 7. 已确认技术结论

1. odin overlay DTBO，base 仅 lahaina.dtb v1（board-id 0x10008）；
   GPU 顶档与 AC 规格存张力，固件实际 base 待解析。
2. DT 无 CPU OPP/频率表（cpufreq-hw LUT）；888 Plus 差异须实机核对。
3. ramoops 原厂布局 0xB0000000/4 MiB（console/pmsg 各 2 MiB），
   与 reserved-memory 固定区静态不重叠；实机读回未验证。
4. WLAN qcacld-3.0 5.1 代 + QCA6490，经 CNSS2 注册（本体不在 WLAN 仓库）。
5. BakaSU：5.4 QGKI 用 Manual Hook 有官方依据；7.3 超出官方上限 6.18，
   SUSFS/Tracepoint 基本不可用（DECISIONS D7）。
6. odin 的 lahaina-qgki_defconfig 为生成物非预置文件。

## 8. 未完成 / 已知问题 / 风险

- 【阻塞】固件下载解析与 defconfig 需用户针对执行风险再次确认。
- 固件结构（boot/vendor_boot/dtbo/vbmeta、ramdisk 模块）全部未实测；
  备份清单未定案；不声称可刷/可启动。
- BakaSU manual-integrate 钩子清单未抓取；两轨编译未验证。
- techpack 移植、闭源 HAL 等阶段 1 风险不变。

## 9. 不应随意修改的文件/接口

- `docs/开发任务书_v1.3.txt` 只读（含签名 URL，绝不抄入 git）。
- 已记录基线 commit/实机参数：更正须追加说明。
- .gitignore 大文件排除不得放宽到固件/克隆/镜像。

## 10. 下一阶段唯一任务范围（阶段 2 补完，优先于阶段 3）

前置：用户针对执行风险再次明确确认（批准下载解包固件只读解析、
运行构建系统做 defconfig；仍不运行固件内二进制/刷机脚本）。

任务：
1. 下载 Android 11 固件到 vendor/odin-android11/（断点续传），
   记录大小与 SHA256 到 checksums/；列分区清单；
   只提取 boot/vendor_boot/dtbo/vbmeta 等小镜像只读解析
   （header/ramdisk 模块/cmdline/dtbo base 集合）。
2. defconfig 验证：7.3.10 arm64 defconfig；odin 5.4 走 generate 流程
   生成 QGKI 配置（隔离源码树污染），只生成 .config。
3. 基于固件实测分区定案备份/救砖清单，请用户确认。

验收：固件 SHA256 入 checksums/；boot/vendor_boot 结构有实测数值证据；
两项 .config 关键项有记录；备份清单经用户确认。
完成即停，更新本交接包或生成 HANDOFF-stage02b，再议阶段 3（7.3 移植/编译）。

## 11. 外部来源清单

- MiCode/kernel_devicetree、MiCode/vendor_qcom_opensource_wlan（odin-r-oss，commit 见 §4）
- https://bakasu.org/zh-Hans/guide/build（只读抓取，未执行其脚本）
- 固件以版本+文件名标识，签名 URL 不记录（见任务书原件）

## 12. 补完记录（2026-12-23，用户知情批准后）

用户原话：“我了解风险，批准下载固件只读解析并运行 defconfig”，
随后表示项目范围内批准的操作继续。§2/§8 的阻塞已解除并补完：
固件已下载校验（6,459,711,181 B，SHA256
36382eef55d78810178e578d06535ce1c0588df61f0ef09f0fac6c87f1af7f57），
boot/boot-gki/vendor_boot/dtbo/dtb/vbmeta 只读解析完成，
defconfig 两项均成功。细节见 docs/stage02-firmware-analysis.md §8，
备份清单定案见 docs/backup-recovery.md，解析脚本
scripts/parse_bootimg.py、scripts/parse_dtb.py，
校验和 checksums/sources.sha256。边界遵守：未运行固件内二进制/
刷机脚本，未解 super，未刷机、未接触实机。
阶段 2 至此完成；完成即停，不声称任何镜像可刷/可启动。

## 13. 阶段 3 建议（唯一明确任务范围）

目标：7.3.10 研究轨首个可编译里程碑（不刷机）。
范围：(1) 基于上游 sm8350.dtsi + 原厂 odin overlay 证据，
建立 odin 板级 DTS 骨架（多 base/选板逻辑保留说明）；
(2) odin GKI 风格 config fragment（补 PSTORE_RAM/CONSOLE/PMSG=y、
LOCALVERSION="-KMnO4-odin" 等，逐项注明来源）；
(3) clang/LLVM 全量编译 arm64 Image（补 bc 等 host 工具），
记录构建日志、产物大小与 SHA256；(4) 保底轨 5.4 QGKI
全量编译作为对照里程碑（同等记录），二者至少完成其一并如实标注。
验收：源码改动可追踪（补丁/commit）、.config 与构建日志齐全、
Image 产物哈希入 checksums/、未验证启动明确标注；
刷写与实机测试不在阶段 3 范围内，须实机备份后另行授权。
