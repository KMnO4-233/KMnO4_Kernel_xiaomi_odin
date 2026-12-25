# 阶段 2 分析：设备树/WLAN/BakaSU 已完成；固件解析与 defconfig 被安全检查拦截

日期：2026-12-23。用户已同意启动阶段 2（含下载 Android 11 固件、补克隆、
defconfig 验证、抓取 BakaSU 指南）。执行中两项触发系统执行风险检查被拦截，
按规则记录后跳过、未绕过；其余两项完成。未刷机、未接触实机。

## 1. 状态总览

| 子任务 | 状态 | 证据 |
|---|---|---|
| A Android 11 固件下载与 boot/vendor_boot/dtbo 解析 | **未执行（安全检查拦截）** | vendor/odin-android11/ 仍为空；无 SHA256 |
| B kernel_devicetree + WLAN 补克隆与分析 | 已完成 | logs/stage02-devicetree.md（详细报告，157 行） |
| C defconfig 轻量验证（7.3.10 + odin 5.4） | **未执行（安全检查拦截）** | logs/stage02-defconfig.md |
| D BakaSU 官方指南核查 | 已完成 | logs/stage02-bakasu-guide.md |

拦截原因（A、C 相同）：对下载内容/工作区的处理触发系统执行风险检查，
系统要求向用户明示"下载并解包固件、运行下载源码的构建系统可能执行其中代码"
这一风险，并取得针对该风险的再次明确同意后才能继续。
阶段 2 的原同意是在风险提示出现前给出的，不能视为对该风险的知情批准。
**下一步需要用户针对此风险再次确认**，然后重派 A、C。

## 2. 固件（未下载）

- 目标：odin_images_V12.5.12.0.RKMCNXM_20211021.0000.00_11.0_cn_0d71adc934.tgz，
  阶段 1 HEAD 核查约 6,459,711,181 字节（≈6.0 GiB），签名 URL 只在任务书原件中，
  未抄入任何文档/日志。
- 因此以下全部**未验证**：固件内分区清单、boot.img/vendor_boot.img 是否独立存在、
  header 版本、ramdisk 与模块放置、dtbo 实际 base 集合、vbmeta 结构。
  源码侧线索（build.config.msm.lahaina 声明 BOOT_IMAGE_HEADER_VERSION=3、
  PAGE_SIZE=4096）不能替代固件实测。
- 备份分区清单**不能定案**（见 §6 草案），必须等固件解析后基于实测分区制定。

## 3. 设备树与 WLAN（子任务 B 结论摘要，证据路径见 logs/stage02-devicetree.md）

新克隆（odin-r-oss 分支均存在，浅克隆，不入 git）：
- kernel/device/kernel_devicetree-odin：`c140e6d34a36ff66ba44fc52760372f165707880`，31 MiB
- kernel/device/vendor_qcom_wlan-odin：`21ca00785c23e6db76c7d63de06e75cbf6b6061b`，135 MiB

关键发现：
1. odin 是 overlay DTBO：`odin-sm8350-overlay.dtbo`，base 仅 `lahaina.dtb`（v1），
   board-id 0x10008 / xiaomi,board-id 7。base 不含 lahaina-v2/v2.1/lahainap，
   与 SM8350-AC 预期存张力：按此构建 GPU 顶档 710 MHz，v2 表才有 840 MHz。
   实际固件 base 组合须以固件解析为准（被拦截，待补）。
2. CPU 4+3+1、三 freq-domain（cpufreq-hw @0x18591000/2000/3000），
   **DT 无 CPU OPP/频率表**，频率在硬件 LUT；888 Plus 差异无法从 DT 确认，
   须实机 sysfs 核对。
3. Thermal：lahaina 49 个 zone + odin 新增 8 个 user_space 板级热区（trip 125°C）。
4. reserved-memory 全清单已列表（hyp@0x80000000 … dfps@0xec900000 + 13 个
   shared-dma-pool，含 cnss_wlan 20 MiB、CMA 32 MiB），odin 链无覆盖。
5. **ramoops 闭环**：DT 无 ramoops 节点；原厂靠 `ramoops_memreserve=4M`，
   实现于原厂内核 fs/pstore/ram.c，地址写死 **0xB0000000**、4 MiB、
   console/pmsg 各 2 MiB、memblock_reserve；与全部固定保留区不重叠（静态检查）。
   实机 iomem/pstore 读回未验证。
6. 外设：触控 ST FTS + xiaomi-touch；指纹 goodix；面板 k8 1080×2400 DSC
   60/90/120 Hz（default-panel 指向 sim 面板占位，存疑）；充电经 pmic-glink/ADSP，
   `wireless-fw-name="idt9412.bin"`、`mi,support-2s-charging`，**DT 无 bq2597x 节点**；
   相机为通用 qcom,cam-sensor 等（型号不在 DT）；音频 cs35l41×2 + wcd938x；
   另有 nxp,sr100 UWB、ir-spi、aw8697 马达、sn-nci NFC。
7. WLAN：qcacld-3.0 5.1 代（cld3 5.1.0.22C / cmn 5.1.1.17I）+ QCA6490，
   经 CNSS2 注册（CNSS2 本体不在该仓库）；无 odin 专用 defconfig。

## 4. defconfig 验证（未执行）

- 计划命令与纯文本证据见 logs/stage02-defconfig.md。工具链：gcc 13.3.0、
  clang 23.1.8、GNU Make 4.3。
- 静态确认：上游 arch/arm64/configs/defconfig 输入存在；
  odin 的 vendor/lahaina-qgki_defconfig 是 generate_defconfig.sh 的生成物，
  非预置文件，获准后应先走 generate 流程（会写源码树，需隔离决策）。
- 两条轨 .config 均未生成，CONFIG 展开结果未验证，不以 fragment 文本冒充。

## 5. BakaSU 指南（子任务 D 结论摘要，详见 logs/stage02-bakasu-guide.md）

- 指南只读抓取成功，未执行其中任何脚本；远程 setup 方式明确不用，
  沿用锁定 commit 以 submodule/固定引用集成。
- 5.4.86 QGKI（保底轨）：Manual Hook 是唯一有官方依据的组合
  （支持 3.4–6.18、non-GKI/GKI 1.0）；Tracepoint 与 GKI 1.0 不兼容须显式排除；
  SUSFS 低于官方 5.10+，不纳入保底轨。
- 7.3.10（研究轨）：超出官方明示上限 6.18；Tracepoint 依赖 GKI2 设施、
  上游 7.3 非 GKI，Kbuild 仅凭版本号误判为 GKI 2.0 是风险；
  SUSFS 无 7.3 分支基本不可用；只能按未验证移植对待。
- 未验证：manual-integrate 钩子清单子页、两轨编译/开机、管理器 APK 兼容性。

## 6. 备份/救砖清单（草案，未定案）

固件未解析，分区表未实测，以下仅为待确认框架，不得当作已确认分区清单：
- 保留官方 Android 11 完整线刷包为最终救砖手段【待下载确认】；
- 备份 boot、vendor_boot（如存在）、dtbo、vbmeta、recovery（如存在）及槽位信息
  【分区清单待固件解析】；
- 记录系统/基带/BL 状态与备份 SHA256；首次刷写前先演练刷回原厂 boot；
- 备用机也先确认无重要数据。刷写须另行取得明确授权。

## 7. 未验证项汇总

固件结构全部（§2）；defconfig 两项（§4）；固件 DTB/DTBO base 集合与选板逻辑；
ramoops 实机读回；CPU/GPU 实际频率与 speed-bin；bq2597x 归属；相机传感器型号；
BakaSU 钩子清单与两轨编译。详见各子任务日志。

## 8. 补完记录（2026-12-23，用户知情批准后执行）

用户原话：“我了解风险，批准下载固件只读解析并运行 defconfig”；
随后表示项目范围内批准的操作继续。边界遵守：只读解析，
未运行固件内任何二进制/刷机脚本，未解 super，未刷机、未接触实机。

### 8.1 固件下载与校验

- 文件：odin_images_V12.5.12.0.RKMCNXM_20211021.0000.00_11.0_cn_0d71adc934.tgz
- 大小：6,459,711,181 字节（与阶段 1 HEAD 核查一致）
- SHA256：36382eef55d78810178e578d06535ce1c0588df61f0ef09f0fac6c87f1af7f57
  （checksums/sources.sha256；签名 URL 未入仓库）
- 下载方式：单连接过慢后改 16 路 Range 分片并行，合并后大小校验一致。
- tgz 清单（logs/stage02b-firmware-listing.log）：images/ 下含
  boot.img 192 MiB、boot-gki.img 96 MiB、vendor_boot.img 96 MiB、
  dtbo.img 16 MiB、dtb.img 5,149,991 B、vbmeta.img 8 KiB、
  vbmeta_system.img 4 KiB、super.img 约 5.87 GB（sparse，未解）、
  cust/userdata/persist 等及 rawprogram0-5.xml、partition.xml。
  **无 recovery.img**；boot-gki.img 不在 rawprogram/partition 清单中。

### 8.2 启动镜像实测结构（scripts/parse_bootimg.py，logs/stage02b-bootparse.log）

- boot.img：header **v3**，page 4096，kernel 47,452,672 B（arm64 Image），
  ramdisk 20,196,053 B（gzip→38,849,792 B，898 条目，含 recovery 资源），
  os 11.0.0 / patch 2021-10，boot cmdline 为空。
  内核版本串 `5.4.86-qgki-gf9d99a97a122`，与实机截图一致。
  ramdisk 内仅 5 个 vendor 音频 dlkm .ko。
- boot-gki.img：header v3，kernel 29,149,696 B，版本串 `5.4.86-gf9d99a97a122`
  （无 -qgki），ramdisk 与 boot.img 基本相同（898 条目）。
  即纯 GKI 核心备选镜像，非线刷默认。
- vendor_boot.img：header **v3**（独立分区实测存在），page 4096，
  vendor ramdisk 1,833,086 B（gzip→7,899,136 B，60 条目），
  dtb 5,149,991 B（与 dtb.img 同大小），dtb_addr 0x1f00000。
  cmdline 含 androidboot.hardware=qcom、console=ttyMSM0 等（全文见日志），
  **不含 ramoops_memreserve**（该参数在内核 CONFIG_CMDLINE，见 §8.4）。
  vendor ramdisk 模块：lib/modules/5.4-gki/ 下 40 个一阶段 .ko
  （clk/pinctrl/qnoc/ufs/smmu 等，modules.load 40 行顺序已记录）
  + lib/modules/msm_drm.ko（4,281,616 B，modules.load 单独一行）。
- dtbo.img：16 MiB 镜像（分区 24 MiB），DTBO header version 0，
  58 个 overlay 条目；odin 条目为 dtbo[39]（394,893 B，
  model "Odin based on Qualcomm Technologies, Inc SM8350"，
  qcom,board-id 0x10008、xiaomi,board-id 7）。
- vbmeta.img：AVB0，algorithm 1（SHA256_RSA2048），含 boot/dtbo/
  vendor_boot 哈希描述符与 vendor/boot/dtbo fingerprint
  （Xiaomi/odin/odin:11/RKQ1.210503.001/V12.5.12.0.RKMCNXM:user/release-keys），
  security_patch 2021-10-01。vbmeta_system.img 同为 AVB0。
  BL 解锁下实际校验行为未实机验证。
- 分区容量（rawprogram 实测）：boot 192 MiB、vendor_boot 96 MiB、
  dtbo 24 MiB、vbmeta/vbmeta_system 各 128 KiB、super 约 8.5 GiB，
  A/B 双槽，无独立 recovery 分区。备份清单据此定案（docs/backup-recovery.md）。

### 8.3 DTB 集合与 GPU 档位张力结论（scripts/parse_dtb.py）

dtb.img / vendor_boot 内 dtb 为 **11 个 base DTB 拼接** + 173 B 尾：
Lahaina V2.1、Lahaina V2、lahaina v1、LahianaP v2.1、LahianaP v2、
LahianaP（v1）、Shima、YUPIK-IOT、Yupik、YUPIKP-IOT、YupikP。
GPU 顶档：Lahaina/LahainaP **v2/v2.1 的 speed-bin 表顶档 840 MHz**
（bin 1/3 含 900 MHz 档），**v1 表顶档 710 MHz**。
结论：阶段 2 前半的 710 vs 840 张力源于设备树仓库 Makefile 默认
只挂 lahaina.dtb（v1）；出厂固件实际打包多 base 集合，
bootloader 按 SoC msm-id/revision 选 base，888 Plus（AC）机型
应落入 v2/v2.1 表（840 MHz 档）。实机实际选中的 base 与 speed-bin
仍须实机核对（未验证），7.3 移植 DT 须保留多 base/选板逻辑或等价方案，
不得只照抄 v1 单 base。

### 8.4 defconfig 验证（logs/stage02b-defconfig.md）

两项均成功（退出码 0），只生成 .config：
- 7.3.10：make ARCH=arm64 LLVM=1 defconfig 成功；
  .config 325,809 B，=y 3304 / =m 1540；ARCH_QCOM=y；
  PSTORE=y 但 PSTORE_RAM=m、CONSOLE/PMSG 未开（研究轨 fragment 需补）。
- odin 5.4 QGKI：隔离副本运行 generate_defconfig.sh
  （vendor/odin-qgki_defconfig）后 make 成功；
  .config 189,693 B，=y 1902 / =m 63；LOCALVERSION="-qgki"、QGKI=y、
  ARCH_LAHAINA=y、PSTORE/RAM/CONSOLE/PMSG 全 =y、
  CMDLINE="ramoops_memreserve=4M"。
- 与 boot.img 内嵌 IKCONFIG（6,992 行，=y 1914/=m 64）对比：
  生成配置与原厂仅 68 行 diff（多为工具链版本与 not-set 差异），
  证明 generate 流程与 user 变体假设基本正确。
  boot-gki 内嵌配置 =y 1535/=m 221、LOCALVERSION=""，为纯 GKI 配置。
- 工具链：clang/LLD 23.1.8、gcc 13.3.0、Make 4.3；
  flex/bison/m4 以隔离解包方式补齐（未系统安装）；bc 仍缺，
  全量编译前需补。两轨实际编译未验证。

### 8.5 阶段 2 结论更新

§1 表格中 A、C 两项已补完；§2/§4/§6 的“未验证/草案”状态
由本节与 docs/backup-recovery.md 取代。仍未验证：实机槽位与分区哈希、
实机选中 DTB base/speed-bin、ramoops 实机读回、AVB 实际行为、
两轨编译与任何启动行为。不声称任何镜像可刷/可启动。
