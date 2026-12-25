# 阶段 1 静态分析：odin 5.4 厂商源码与上游 7.3.10 SM8350 支持

日期：2026-12-23。方法：浅克隆后静态阅读（文件清单 / 配置 / DTS 文本），未编译、未运行任何源码内脚本。

## 1. odin 厂商源码（kernel/device/xiaomi-odin-5.4）

- 来源：MiCode/Xiaomi_Kernel_OpenSource 分支 `odin-r-oss`
  commit `f82406097ede3943a96c08b95bd1f5b5149ee0f0`（2021-08-10，
  "Kernel: Xiaomi kernel changes for MIX 4 Android R"），浅克隆大小 1.4 GB，74,043 个文件。
- `Makefile`：VERSION=5 PATCHLEVEL=4 SUBLEVEL=86，即 **Linux 5.4.86**，
  与实机原厂内核字符串 `5.4.86-qgki-gf9d99a97a122` 的版本部分一致。
- `android/GKI_VERSION` 内容：`LTS_5.4.86_884688fe0cd4`；
  `android/` 下有 `abi_gki_aarch64_qcom`、`abi_gki_aarch64_xiaomi`（见 odin_GKI.config
  的 `CONFIG_UNUSED_KSYMS_WHITELIST`）等 KMI 白名单。
  **结论（静态证据）：odin 原厂不是纯非 GKI，而是高通 QGKI 变体**——
  以 ACK 5.4 GKI 为核心、厂商驱动以模块（=m）形式放在 vendor 侧，
  再叠加 QGKI fragment 把一部分厂商功能编入核心。阶段 0 评估中"5.4 非 GKI"的说法据此修正。

### 配置组织

- 无单一 `odin_defconfig`。`build.config.msm.lahaina` 定义
  `MSM_ARCH=lahaina`、`BRANCH=msm-5.4`、
  `VARIANTS=(qgki-debug qgki-consolidate qgki gki gki-only)`、
  `BOOT_IMAGE_HEADER_VERSION=3`、`BASE_ADDRESS=0x80000000`、`PAGE_SIZE=4096`。
  （注：这是源码构建配置里的 header 版本声明；实机 Android 11 固件的实际
  boot/vendor_boot 结构仍须阶段 2 解析固件实测，不能只凭此行下结论。）
- `build.config.msm.gki`：`DEFCONFIG=vendor/${MSM_ARCH}-${VARIANT}_defconfig`，
  由 `scripts/gki/generate_defconfig.sh` 把 fragment 拼装生成；
  qgki 变体 = gki_defconfig + GKI fragment（allyes 化）+ QGKI fragment + debugfs fragment。
- 关键 fragment（`arch/arm64/configs/vendor/`）：
  - `odin_GKI.config`：`CONFIG_ARCH_LAHAINA=y`、大量厂商驱动 `=m`
    （如 `CONFIG_QCOM_KGSL=m`、`CONFIG_PINCTRL_LAHAINA=m`、`CONFIG_MSM_GCC_LAHAINA=m`、
    `CONFIG_IPA3=m`、`CONFIG_CNSS2=m`），即 Vendor Kernel Modules 清单的来源。
  - `odin_QGKI.config`：`CONFIG_LOCALVERSION="-qgki"`（**这就是实机内核字符串
    `5.4.86-qgki-...` 中 `-qgki` 的来源**）、`CONFIG_QGKI=y`、`CONFIG_SCHED_WALT=y`、
    `CONFIG_QCOM_KGSL=y`（编入核心）、触控/指纹/充电等小米设备驱动
    （`CONFIG_TOUCHSCREEN_ST_FTS_V521_SPI=m`、`CONFIG_FINGERPRINT_GOODIX_FOD=m`、
    `CONFIG_BQ2597X=y`、`CONFIG_MI_WIRELESS=y` 等）。
- 同目录还有 lahaina/haydn/star/venus 等同平台机型的 GKI/QGKI fragment，可作交叉参考。

### DTS：本仓库没有 odin/lahaina 设备树（重要发现）

- `arch/arm64/boot/dts/qcom/` 只有 63 个文件，最新到 sdm845 一代，
  **无 lahaina、无 odin、无 sm8350 的 DTS/DTSI**（全目录 grep "lahaina" 无命中）。
- 即小米把设备树放在独立仓库（MiCode/kernel_devicetree 的 odin-r-oss 分支，
  阶段 0 检索时见过其索引行；本阶段未克隆、未核实其 commit）。
  **阶段 2 首要任务之一：克隆 kernel_devicetree 并核对 odin DTS/DTBO 组织方式。**
- 因此本阶段无法从本仓库核对 SM8350-AC 的 CPU 频率表 / OPP / 热管理节点——
  这些都在设备树仓库或固件 DTBO 里，未验证，禁止臆测。源码侧只有配置线索：
  `CONFIG_ARM_QCOM_CPUFREQ_HW=y`（硬件调频）、`CONFIG_QTI_THERMAL=y`、
  `CONFIG_CPU_FREQ_GOV_SCHEDUTIL=y` + WALT 调度。

### 驱动规模（移植工作量证据）

- `techpack/` 共 1,531 个文件：audio 543、camera 470、display 329、dataipa 134、video 50。
- `drivers/gpu/msm/`（KGSL/Adreno 厂商驱动）105 个文件；
  `drivers/soc/qcom/` 160 项、`drivers/clk/qcom/` 144 项。
- WLAN 的 qcacld 驱动不在本仓库 `drivers/` 下（只有 staging/wlan-ng），
  应在独立的 vendor_qcom_opensource_wlan 仓库——又一个阶段 2 要补的来源。

### pstore / ramoops 现状（静态证据）

- `odin_QGKI.config` 已启用：`CONFIG_PSTORE=y`、`CONFIG_PSTORE_RAM=y`、
  `CONFIG_PSTORE_CONSOLE=y`、`CONFIG_PSTORE_PMSG=y`（无 PSTORE_FTRACE），
  且 `CONFIG_CMDLINE="ramoops_memreserve=4M"` + `CONFIG_CMDLINE_EXTEND=y`。
- `gki_defconfig` 也有 PSTORE/CONSOLE/RAM。
- reserved-memory 的具体物理布局在设备树（不在本仓库），**未核实**；
  4M 预留的实际地址与冲突情况须阶段 2 结合 DTBO/实机 /proc/iomem 核查，
  在此之前不得照抄到 7.3 启用。

## 2. 上游 Linux 7.3.10 对 SM8350 的支持（kernel/upstream/linux-7.3.10）

浅克隆大小 2.1 GB，`Makefile` 为 7.3.10，HEAD commit
`ea5adf2e9e933a41805de530979d773340ee0cc0`（2026-12-19，"Linux 7.3.10"；
注：`git ls-remote` 得到的 `b91e0e37...` 是 annotated tag 对象，peeled commit 为此值）。

有（引用路径）：

- SoC DTS：`arch/arm64/boot/dts/qcom/sm8350.dtsi`，及板级
  `sm8350-hdk.dts`、`sm8350-mtp.dts`、`sm8350-microsoft-surface-duo2.dts`、
  `sm8350-sony-xperia-sagami*.dts`。**无 odin / 无任何小米 SM8350 板级 DTS**
  （qcom 目录下小米 DTS 最新到 sm8250 的 elish/pipa）。
- CPU 拓扑：sm8350.dtsi 中 4×Cortex-A55 + Cortex-A78 集群，
  `clocks = <&cpufreq_hw N>` + `qcom,freq-domain`（硬件调频，频率表在固件/硬件，
  DTS 里无 CPU OPP 表；888 Plus 的 3.0 GHz 上限如何体现**未核实**）。
- Clock：`drivers/clk/qcom/gcc-sm8350.c`、`gpucc-sm8350.c`、`videocc-sm8350.c`
  （无 dispcc/camcc-sm8350 专用文件，grep 仅见 dispcc-sm8250）。
- Pinctrl：`drivers/pinctrl/qcom/pinctrl-sm8350.c`。
- Interconnect：`drivers/interconnect/qcom/sm8350.c`；IOMMU 有 qcom 适配
  （`drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c` 含 sm8350 引用）。
- GPU：`drivers/gpu/drm/msm/adreno/a6xx_catalog.c` 有 A660 条目
  （`a660_sqe.fw` / `a660_gmu.bin` / `a660_zap.mdt` 固件依赖）——
  这是上游 freedreno 路线，与原厂 KGSL + Android HAL 路线不兼容，
  不能直接替代原厂 Vendor 的图形栈。
- Thermal：`drivers/thermal/qcom/` 有 tsens 系列（通用），无 sm8350 专用文件命中。
- pstore：arm64 `defconfig` 含 `CONFIG_PSTORE_RAM=m`（模块形式）。

无 / 未发现（grep 无 sm8350 命中）：

- Camera：`drivers/media/platform/qcom/camss/` 无 sm8350 支持命中；
  原厂相机走 techpack/camera（470 文件）+ 闭源 HAL，上游无等价物。
- Audio：`sound/soc/qcom/` 无 sm8350 命中；原厂走 techpack/audio（543 文件）。
- WLAN：`drivers/net/wireless/ath/ath11k/` 无 sm8350 命中；
  原厂走 CNSS2/ICNSS2 + qcacld（独立仓库）。
- 显示：上游 msm DRM 有 DSI/DP 框架，但 odin 面板/屏下前摄相关
  （techpack/display 329 文件 + 小米私有逻辑）无上游等价物，未逐项核对。

**小结**：上游 7.3.10 能提供 SM8350 的"骨架"（DTS SoC 层、clock、pinctrl、
interconnect、cpufreq-hw、freedreno A660），足够做启动 bring-up 研究；
但要跑原厂 Android Vendor（相机/音频/基带/图形 HAL），缺口仍是整个
techpack + 小米设备驱动层，与阶段 0 判断一致。

## 3. BakaSU（kernel/bakasu）

- 来源：github.com/Baka-SU/BakaSU，浅克隆 44 MB，
  HEAD `ed005f8dd0eef218ec2b8b7f06a22004797a9c09`（与阶段 0 ls-remote 一致）。
  放置位置选 `kernel/bakasu/`（独立源码树，集成时以补丁/链接方式引入，不入 git）。
- 静态阅读 `kernel/Kconfig` 的证据：
  - `config KSU`（tristate，可编为 LKM）、`config KSU_MANUAL_HOOK`
    帮助文本标注 "Support for kernel 3.4+"；
  - `config KSU_SUSFS` 帮助文本标注 SUSFS 官方支持 5.10+，
    且内核侧 SUSFS 兼容需自行完成。
- 官方构建指南页面本阶段已抓取，但抓取结果未通过安全检查，
  故**未按其内容执行任何步骤**（尤其未运行任何远程脚本），
  上面结论只来自仓库内 Kconfig 文本。指南细节待后续以可信方式复核。
- 与 7.3 的冲突点：**未验证**。已知风险面：手动钩子要改的核心文件
  （execve/setuid/input 等路径）在 5.4→7.3 间 API 已多次变化；
  SUSFS 补丁按内核版本分支提供，是否有 7.3 分支未核实。
  阶段 5 前需先做一次"在 7.3.10 树上试打补丁"的静态评估。
