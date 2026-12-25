# 源码基线关系与证据（阶段 1，2026-12-23 实测）

## 基线一览

| 组件 | 来源 | 版本/分支 | commit | 本地位置 | 大小 |
|---|---|---|---|---|---|
| 上游 Linux | git.kernel.org stable | tag v7.3.10 | `ea5adf2e9e933a41805de530979d773340ee0cc0` | `kernel/upstream/linux-7.3.10/` | 2.1 GB |
| ACK | android.googlesource.com/kernel/common | android-mainline（滚动） | `2b61eb911346e930d0453e4b405b52f6c17df1f1` | `kernel/ack/common-android-mainline-sparse/`（sparse，仅根目录文件） | 16 MB |
| 小米 odin 厂商内核 | github.com/MiCode/Xiaomi_Kernel_OpenSource | odin-r-oss | `f82406097ede3943a96c08b95bd1f5b5149ee0f0` | `kernel/device/xiaomi-odin-5.4/` | 1.4 GB |
| BakaSU | github.com/Baka-SU/BakaSU | main HEAD | `ed005f8dd0eef218ec2b8b7f06a22004797a9c09` | `kernel/bakasu/` | 44 MB |

克隆方式均为 `git clone --depth 1`（ACK 为 `--filter=blob:none --sparse`）。
源码克隆不入本项目 git（见 .gitignore），复现靠上表 commit。

## 各基线说明

### 上游 Linux 7.3.10

- `Makefile`：7.3.10；HEAD 提交信息 "Linux 7.3.10"（2026-12-19）。
- 阶段 0 记录的 `b91e0e378a9a4fe3738e381f1c0a64422ac64cd3` 是
  `refs/tags/v7.3.10` 的 annotated tag 对象 ID，peeled 后的 commit 即上表值。
  v7.3 的 tag 对象为 `091b06388b117fefdcb63336ac09956a4914b961`（未克隆，仅 ls-remote）。
- 选 7.3.10 而非 7.3.0 的理由见 DECISIONS.md D1。

### ACK android-mainline 与 7.3 的关系（重要，防误读）

- `git ls-remote` 实测：android-mainline = `2b61eb91...`（2026-12-23 的合并提交，
  提交信息含 "Merge tag 'auxdisplay-v7.4-1' ... into android-mainline"）；
  另查得 android17-6.18 = `ed4eb7cd...`、android16-6.12 = `414423a6...`。
- sparse 克隆根目录 `Makefile` 显示 VERSION=7 PATCHLEVEL=3 SUBLEVEL=0。
- **解读**：android-mainline 是跟随上游主线的滚动开发分支，此刻处在 7.3 发布后、
  向 7.4 演进的阶段（Makefile 尚未/刚要 bump、已在合入 v7.4 的子系统 tag）。
  它**不是**一个冻结的 "Android 7.3 GKI" 发布：没有已冻结的 KMI、
  没有对应的 a18-7.3 认证分支（按 AOSP 节奏 2027-05 才开始，阶段 0 已核查）。
  分支名和 Makefile 版本号都不能当作"7.3 GKI 基线已就绪"的证明。
- 本项目当前策略：以**上游 v7.3.10 stable** 为可复现基线；
  ACK 的 Android 专用补丁（binder、ashmem/DMABUF、SELinux 扩展、GKI 配置等）
  需要时从 android-mainline 按 commit cherry-pick 并逐条记录，
  或等 a18-7.3 分支出现后评估切换。sparse 克隆只用于核对 Makefile，
  完整 ACK 树未下载（体积大，阶段 1 不需要）。

### 小米 odin 厂商内核 5.4.86（QGKI）

- `Makefile` 5.4.86，与实机 `5.4.86-qgki-gf9d99a97a122` 对应；
  `-qgki` 来自 `arch/arm64/configs/vendor/odin_QGKI.config` 的
  `CONFIG_LOCALVERSION="-qgki"`；`android/GKI_VERSION` = `LTS_5.4.86_884688fe0cd4`。
- 结构：ACK android11-5.4 GKI 核心 + 高通 msm-5.4（lahaina）+
  小米 odin fragment（odin_GKI.config / odin_QGKI.config）+ techpack
  （audio/camera/display/dataipa/video，共 1,531 文件）。
- **缺件**：本仓库无 lahaina/odin 设备树（DTS 在 MiCode/kernel_devicetree
  独立仓库，未克隆）；WLAN qcacld 驱动不在本仓库（独立仓库，未克隆）。
  两者都是阶段 2 必须补齐的来源，在此明确记录，不假装已齐全。

### BakaSU

- 独立仓库浅克隆于 `kernel/bakasu/`。`kernel/Kconfig` 证据：
  KSU 为 tristate（可 LKM）、手动钩子标注支持 3.4+、SUSFS 官方支持 5.10+
  且内核侧兼容需自行完成。与 7.3 的实际兼容性**未验证**（见 stage01-analysis.md §3）。

## 基线关系图（文字版）

```
上游 Linux 7.3.10 (stable, ea5adf2e) ── 本项目研究轨基线
        │  (ACK 持续合入上游主线)
ACK android-mainline (滚动, 2b61eb91, Makefile 7.3.0, 向 7.4 演进)
        │  (未来 a18-7.3 分支预计 2027-05，KMI 届时冻结)
        ┆
ACK android11-5.4 GKI (LTS_5.4.86) ── 高通 msm-5.4 lahaina QGKI
                                        └─ 小米 odin fragment + techpack
                                           = 实机原厂内核 5.4.86-qgki
BakaSU (ed005f8d) ── 待集成到上述任一基线，方式/冲突未验证
```

## 固件可达性核查（仅 HEAD，未下载）

2026-12-23 对任务书中 4 个固件 URL 做 HEAD 请求（签名参数不记录在此）：

| 固件 | 文件名 | HTTP | Content-Length |
|---|---|---|---|
| HyperOS 1 / Android 14 | miui_ODIN_OS1.0.8.0.UKMCNXM_68477e189f_14.0.zip | 200 | 5,869,960,013（≈5.5 GiB） |
| MIUI 14 / Android 13 | odin_images_V14.0.8.0.TKMCNXM_20231120.0000.00_13.0_cn_c306c1fd79.tgz | 200 | 7,132,405,468（≈6.6 GiB） |
| MIUI 12.5 / Android 11 | odin_images_V12.5.12.0.RKMCNXM_20211021.0000.00_11.0_cn_0d71adc934.tgz | 200 | 6,459,711,181（≈6.0 GiB） |
| Xiaomi 15 Ultra / Android 16（研究样本） | xuanyuan_images_OS3.0.314.0.WOACNXM_20260911.0000.00_16.0_cn_de93edd1bb.tgz | 200 | 12,883,138,947（≈12.0 GiB） |

四套合计约 30 GiB。本机磁盘可用约 149 GB，空间够，但阶段 1 按任务范围未下载；
建议阶段 2 先只下 Android 11 一套（与实机当前系统一致），其余按需。
下载后必须记录 SHA256 到 checksums/（目前无下载文件，见 checksums/sources.sha256 说明）。
