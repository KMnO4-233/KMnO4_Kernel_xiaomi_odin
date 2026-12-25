# KMnO4-Kernel — 阶段 1–7 暂存分支（muse/kmno4-stage1-5）

Xiaomi MIX 4（odin，Snapdragon 888 Plus / SM8350-AC）Linux 7.3 GKI 内核移植研究工程的
阶段 1–5 文档、补丁、配置、脚本、校验和与已回收编译产物。双轨路线：
5.4 QGKI + BakaSU 保底轨 + 7.3 研究轨，首个实机基准对齐 Android 11 固件。

> **状态：全部产物未验证启动。** v1（5.4+BakaSU 与 7.3.10 实验版）fastboot boot
> 临时启动均黑屏（无 Mi logo、有震动、pstore 无日志），诊断见
> `docs/stage05-diagnosis.md`；v2 对照镜像测试结果待实机回传。
> 本分支任何镜像/Image 均禁止直接 flash；实机操作须先备份并取得明确确认。

## 内容

- `docs/` — 阶段 0–5c 文档：可行性、源码基线、固件分析、编译、打包、黑屏诊断、
  stage05b/c 分支预制、刷机/备份指南、交接记录（任务书原文不入仓）。
- `patches/` — odin DTS 骨架、BakaSU 链接与 Manual Hook 补丁。
- `configs/` — 5.4 BakaSU / INIT_STACK、7.3 config fragment。
- `scripts/` — 构建与 bootimg/DTB/AVB footer 解析校验脚本。
- `checksums/` — 源码与各阶段产物 SHA-256 记录。
- `artifacts/` — 已回收的 CNB 编译产物：7.3.10 LTO_NONE / Full LTO Image 与 odin DTB
  （附 SHA256SUMS，未验证启动，见 `artifacts/README.md`）。
- `mix1/` — 预留：MIX 1（lithium）澎湃 OS 4 移植轨产物位置（见 `mix1/README.md`）。
- 5.4 clang11+BakaSU 与 MIX1 3.18+BPF 产物已回收补入 `artifacts/`、`mix1/`。

## 阶段状态（截至 2026-12-25）

- 阶段 1–5 已完成（本地仓库 commit `4f2a1f5`，含 stage05b/c 分支预制）。
- v2 六个对照镜像已打包校验（均未验证启动），测试顺序：CONTROL（原厂 kernel
  重打包 trimmed）→ 5.4 无 BakaSU trimmed → 5.4 BakaSU trimmed，全部
  fastboot boot、禁止 flash；7.3 trimmed 最后。结果待回传。
- 固件、release boot.img、build 目录与 kernel 源码克隆不入本分支；
  来源与 commit 见 `docs/source-baseline.md`。

原则：以真实源码 commit、构建日志和实机测试证据为准；未验证事项明确标注，
不以版本字符串或任务清单代替证据。

## 2026-12-26 里程碑补入（未验证启动）

- 阶段 6：`docs/stage06-clang11-modules.md`、`checksums/stage06.sha256`、
  `artifacts/kmno4-54-clang11-modules.tar.gz`（99 个 .ko）与 manifest。
- 阶段 7 DTS 产物：`artifacts/Image-7.3.10-KMnO4-odin-{lto-none,full-lto}-UNTESTED`
  与 `artifacts/sm8350-xiaomi-odin.dtb`（文档见 `docs/stage07-dts-expansion.md`）。
- MIX1 阶段 4：`mix1/reports/STAGE4-B1-EROFS-2026-12-26.md`、
  `mix1/kernel/patches/stage4/` 两补丁+config、B1 与 B1+erofs 两版 Image.gz-dtb。

全部新增产物**已编译、未验证启动**，禁止直接 flash。
