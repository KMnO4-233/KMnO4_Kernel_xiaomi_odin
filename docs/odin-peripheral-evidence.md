# odin DTS 外设节点证据表（研究轨，阶段 4）

日期：2026-12-23。范围：只做证据梳理，不改 DTS 骨架、不编译、不刷机。
所有条目均经本次实测 grep 核对（原厂 DT / 原厂 5.4 树 / 上游 7.3.10 树），
不只抄旧报告；与旧报告不符之处在 §5 集中列出，各节内亦标注。

## 0. 方法、路径缩写与分级

源码基线（与 docs/PROJECT_STATUS.md 一致）：

- `DT/` = `kernel/device/kernel_devicetree-odin/qcom/`（odin-r-oss `c140e6d3`）；
  odin 板级链：`odin-sm8350-overlay.dts` → `odin-sm8350.dtsi`（733 行）
  → `odin-pinctrl.dtsi`、`xiaomi-sm8350-common.dtsi`（331 行，六款小米
  SM8350 板共用）、`odin-audio-overlay.dtsi`（134 行）、
  `camera/odin-sm8350-camera-sensor.dtsi`（797 行）；
  common 再引入 `lahaina-pmic-overlay.dtsi`、
  `display/lahaina-sde-display-mtp.dtsi`、`lahaina-thermal-overlay.dtsi`。
  SoC base 为 `lahaina.dtsi`（5,785 行）及其 include 的
  usb/gpu/thermal/audio/vidc/cvp/pcie/camera/sde 等 dtsi。
  注意：原厂是 base DTB + overlay DTBO 组织；下文「原厂 DT 证据」指
  base+overlay 合并后的有效节点，引用时给出定义/覆盖所在文件。
- `V/` = `kernel/device/xiaomi-odin-5.4/`（原厂 5.4 QGKI 树，含 techpack）。
- `WLAN/` = `kernel/device/vendor_qcom_wlan-odin/`（qcacld-3.0 等）。
- `U/` = `kernel/upstream/linux-7.3.10/`（上游 7.3.10，含阶段 3 的
  odin DTS 骨架 patch；其余为上游原样）。
  上游 SoC 节点主要在 `U/arch/arm64/boot/dts/qcom/sm8350.dtsi`
  （4,636 行，下称 sm8350.dtsi），板级参考有
  `sm8350-mtp.dts`、`sm8350-hdk.dts`、
  `sm8350-sony-xperia-sagami.dtsi`（921 行，下称 sagami）。
- 核对方法：对每个 compatible/驱动名在 DT 链、V 的
  drivers/sound/techpack/net、U 的 drivers/sound/net 中做文件名清单
  + 定向 rg grep；「无」指在上述范围内 grep 无命中，不等于全世界不存在。

难度分级（按任务书定义）：

- **低**：上游已有驱动，仅需 DT（启用节点/供电/pinctrl/属性翻译）。
- **中**：上游有框架/同族驱动，需适配（新写 panel/machine 等薄层、
  compatible/属性对齐、固件路径与用户态配合）。
- **高**：需移植 vendor 驱动（原厂树里有源码，但要跨 5.4→7.3 适配）。
- **极高**：闭源依赖（HAL/TEE/固件/用户态库不在开源树内，
  内核驱动只是其中一环）。

重要前提：上游 sm8350.dtsi 比阶段 1 记录的完整得多——已含
gcc/gpucc/videocc/dispcc、pinctrl、interconnect、SMMU、GENI QUP、
PCIe、UFS、USB、Adreno 660、DPU/DSI、iris 视频、IPA、cpufreq-epss、
tsens + thermal-zones、ADSP/CDSP/SLPI/MPSS remoteproc（pas）、
fastrpc，以及 `pm8350/pm8350b/pm8350c/pmk8350/pmr735a/pmr735b.dtsi`
六个 PMIC dtsi。研究轨的主要缺口在板级外设与 vendor 专有栈，
不在 SoC 骨架。详见 §5 纠正 1。

## 1. 总表

| # | 外设 | 原厂 compatible / 节点 | 上游 7.3 有无 | 难度 |
|---|---|---|---|---|
| 1 | 触控 ST FTS | `st,spi` fts@0 | 无（仅 `st,stmfts` 旧芯片） | 高 |
| 2 | xiaomi-touch 抽象层 | `xiaomi-touch` | 无 | 高 |
| 3 | 指纹 Goodix | `goodix,fingerprint` | 无 | 极高 |
| 4 | 面板 k8 1080×2400 DSC 120Hz | 无 compatible 的 vendor panel 节点 | 无 k8 panel 驱动 | 中 |
| 5 | 显示 DRM/DPU/DSI | `qcom,mdss_mdp`/`qcom,dsi-display` | 有（sm8350 DPU/DSI） | 低 |
| 6 | GPU Adreno 660 | `qcom,kgsl-3d0` chipid 0x06060000 | 有（freedreno a660） | 低 |
| 7 | 充电/电量（pmic-glink 基本面） | `qcom,pmic-glink`+`qcom,battery-charger` | 有（pmic_glink+battmgr） | 中 |
| 8 | 无线充 idt9412 + 2S 充电 | `qcom,wireless-fw-name`/`mi,support-2s-charging` | 无 | 极高 |
| 9 | 音频功放 cs35l41×2 | `cirrus,cs35l41` @0x40/0x42 | 有（同 compatible） | 低 |
| 10 | 音频 codec/声卡 wcd938x+bolero | `qcom,wcd938x-codec`/`qcom,lahaina-asoc-snd` | 部分（wcd938x 有，bolero/machine 无） | 高 |
| 11 | 相机（4 sensor + ISP 栈） | `qcom,cam-sensor` 等通用节点 | 无 sm8350 camss | 极高 |
| 12 | UWB NXP SR100 | `nxp,sr100` | 无 | 高 |
| 13 | NFC | `qcom,sn-nci` sn-nci@28 | 无（nxp-nci 为另一 compatible） | 高 |
| 14 | 马达 AW8697（+PM8350B hv-haptics） | `awinic,aw8697_haptic` @0x5a | 无（仅 aw86927） | 高 |
| 15 | 红外 IR | `ir-spi` ir-spi@0 | 有框架（`ir-spi-led`） | 中 |
| 16 | WLAN QCA6490 | `qcom,cnss-qca6490` | 无（ath11k 不支持 QCA6490） | 极高 |
| 17 | 蓝牙 QCA6490 | `qcom,qca6490` bt_qca6490 | 无 qca6490-bt | 高 |
| 18 | USB（dwc3+PHY） | `qcom,dwc-usb3-msm`/`snps,dwc3` | 有（sm8350-dwc3 等） | 低 |
| 19 | UFS | `qcom,ufshc`+`qcom,ufs-phy-qmp-v4-lahaina` | 有（sm8350-ufshc+qmp-ufs） | 低 |
| 20 | 传感器（SSC/SLPI） | `qcom,msm-ssc-sensors` | 无（仅 slpi-pas/fastrpc） | 极高 |
| 21 | PMIC 家族 + PM8008 | `qcom,spmi-pmic`×6 + `qcom,i2c-pmic` | 有 dtsi 与多数子驱动 | 中 |
| 22 | Thermal | `qcom,tsens24xx`×2 + 49+8 zone | 有 tsens/zones，缺 policy-engine/BCL | 中 |
| 23 | CPU cpufreq-hw | `qcom,cpufreq-hw-epss` | 有（sm8350-cpufreq-epss） | 低 |
| 24 | Modem + IPA | `qcom,mss` + `qcom,ipa`（IPAv4.9） | 有（mpss-pas + sm8350-ipa） | 中 |
| 25 | ADSP/CDSP/SLPI remoteproc | pil 节点 + glink 边 | 有（*-pas + fastrpc） | 中 |
| 26 | 视频编解码 iris/vidc | lahaina-vidc 节点 | 有（sm8350-iris，fallback sm8250-venus） | 低 |
| 27 | CVP/EVA | `qcom,cvp`/`evass` pil | 无 | 高 |
| 28 | PCIe | pcie0（WLAN）/pcie1 disabled | 有（pcie-sm8350） | 低 |
| 29 | QUPv3 GENI（I2C/SPI/UART） | qupv3_se* 节点 | 有（geni-se，i2cN/spiN） | 低 |
| 30 | 时钟/互连/pinctrl/SMMU/RPMH | lahaina 各 cc/qnoc/tlmm | 有（sm8350 系列） | 低 |
| 31 | 按键/霍尔/extcon | `gpio-keys`+hall_key | 有 | 低 |
| 32 | 60GHz wil6210 | `qcom,wil6210`（common 置 ok） | 有 wil6210 驱动 | 中（实装未证实） |
| 33 | USB-C 开关 fsa4480 + UCSI/altmode | `qcom,fsa4480-i2c`/`qcom,ucsi-glink`/`qcom,altmode-glink` | 部分（fsa4480/ucsi_glink 有，altmode 缺） | 中 |
| 34 | 闪光灯/LED | `qcom,pm8350c-flash-led`/`qcom,camera-flash` | 有 spmi-flash-led | 低 |
| 35 | 安全子系统 qseecom/spcom/spss | `qcom,qseecom`/`qcom,spcom` | 部分（qcom_qseecom 为另一接口） | 极高 |

计数：低 12、中 9、高 8、极高 6，共 35 项（明细见 §4）。

## 2. 逐项证据

### 1. 触控 ST FTS

- 原厂 DT：`DT/odin-sm8350.dtsi:81-176` `&qupv3_se11_spi/fts@0`，
  `compatible = "st,spi"`，irq gpio23、reset gpio22、SPI 7 MHz，
  `panel = <&dsi_k8_42_02_0a_dsc_cmd>`，x/y-max 10800/24000
  （10 倍超分坐标），FOD 区域（4180,16810,2420×2410），
  `fts,support-fod`，固件名 `st_fts_k8.ftb`/`st_fts_k8_thp.ftb`，
  cfg_0 tp-vendor 0x38。供电 avdd=`touch_avddsource_vreg`
  （common:79-88，gpio132 fixed regulator）、vdd=L2C。
- 原厂驱动：`V/drivers/input/touchscreen/fts_spi/fts.c:8060`
  `.compatible = "st,spi"`（另有 `fts_521/` 与 `st/` 两套同族驱动，
  `st/fts.c:6399` 为 `st,fts`，与 odin 节点不匹配，勿混用）。
- 上游 7.3：无 `st,spi`。仅 `U/drivers/input/touchscreen/stmfts.c:836`
  `st,stmfts`（旧代 STM FTS，I2C 为主），与本芯片协议/固件格式
  是否兼容未证实，不能假设可直接用。
- 难度：**高**（移植 fts_spi vendor 驱动 + 固件文件依赖；
  FOD/THP 与显示、指纹的联动在用户态）。
- 未验证：触控 IC 具体型号（DT 只给 vendor id 0x38 与固件名）、
  固件文件来源与许可、stmfts 可否适配。

### 2. xiaomi-touch 抽象层

- 原厂 DT：`DT/odin-sm8350.dtsi:22-26` 与
  `DT/xiaomi-sm8350-common.dtsi:73-77` 各有一份同名
  `xiaomi_touch { compatible = "xiaomi-touch"; }`，合并后是同一节点
  （不是两个设备，见 §5 纠正 3）。
- 原厂驱动：`V/drivers/input/touchscreen/xiaomi/xiaomi_touch.c:610`
  `.compatible = "xiaomi-touch"`（小米触控模式/手势抽象层，
  供 MIUI 用户态调用）。
- 上游 7.3：无。
- 难度：**高**（单文件 vendor 驱动移植本身不大，但其 ioctl/sysfs
  接口是 MIUI 专有；若目标系统不用该接口，可考虑不移植——
  这是产品决策，不是技术阻塞）。
- 未验证：目标用户态是否依赖该接口。

### 3. 指纹 Goodix

- 原厂 DT：`DT/odin-sm8350.dtsi:28-34` `&soc/fingerprint_goodix`，
  `compatible = "goodix,fingerprint"`，reset gpio39、irq gpio38，
  供电 L11C 固定 3.008 V（:54-60，boot-on/always-on）。
  注意节点挂在 `&soc` 下、无 SPI 总线父节点信息，实际总线连接
  方式在 DT 中未表达（未证实）。
- 原厂驱动：`V/drivers/input/fingerprint/goodix_fod/`
  （gf_spi.c:65 `GF_SPIDEV_NAME "goodix,fingerprint"`，
  字符设备 `goodix_fp_spi` + netlink.c + platform.c；
  内核侧只是 SPI 通道与中断上报，识别算法不在内核）。
- 上游 7.3：无指纹驱动（goodix 命中均为触控/HID）。
- 难度：**极高**（Goodix HAL + TEE 侧模板/匹配为闭源；
  移植 gf_spi 只能得到通道，功能完整性取决于闭源栈能否在
  7.3 上运行，未证实）。
- 未验证：传感器具体型号、SPI 挂载总线、TEE 应用兼容性。

### 4. 面板 k8（1080×2400 DSC 120Hz）

- 原厂 DT：`DT/display/dsi-panel-k8-42-02-0a-dsc-cmd.dtsi`
  （1,883 行），节点 `dsi_k8_42_02_0a_dsc_cmd:
  qcom,mdss_dsi_k8_42_02_0a_dsc_cmd`（:2），**无 compatible 属性**
  （vendor SDE 按节点名/面板 ID 匹配，非 OF 驱动匹配）。
  panel-name `xiaomi 42 02 0a cmd mode dsc dsi panel`，cmd mode、
  DSC 1.1（slice 1080×12、bpc 10、bpp 8）、三档 timing
  60/90/120 Hz 均为 1080×2400（:49-675），物理尺寸 695×1545
  （0.1mm 单位），HDR 色域/峰值亮度属性齐全。
  文件后半（:681 起）有 `mi,*` 覆盖：panel-id
  `<0x00004B38 0x00420200>`、local-HBM/AOD/FOD 相关命令索引，
  并重复一份 display-timings 注入 mi 命令序列。
  板级覆盖在 `DT/xiaomi-sm8350-common.dtsi:279-289`：
  供电 `dsi_panel_pwr_supply_k8`、背光 DCS 控制、亮度 2–4095、
  TE gpio82、reset gpio24。
  但 `&sde_dsi/qcom,dsi-default-panel` 在 odin 链最终指向
  `dsi_prim_sim_vid`（odin:410-415，覆盖 common 的 dsi_sim_vid），
  且该 sim 节点被塞了 k8 的供电/reset（odin:404-408）——
  真实面板靠 bootloader 探测/替换 default-panel 的迹象，
  静态无法确认最终指向（与旧报告一致，仍未证实）。
- 原厂驱动：`V/techpack/display/msm/`（SDE/DSI + `mi_disp/`
  小米显示扩展，面板参数全在 DT 命令序列中）。
- 上游 7.3：无 k8/xiaomi panel 驱动（`U/drivers/gpu/drm/panel/`
  有 samsung/visionox 等；visionox-r66451 与 common 里
  amoled-ecm 列表的 r66451 同名，但那不是 odin 的 k8 面板，
  不得混用）。上游 panel 框架 + msm DSI/DSC 支持齐全，
  命令序列可从原厂 DT 提取改写为 panel 驱动。
- 难度：**中**（新写一个 panel 驱动：三档 timing + DSC 参数 +
  on/off/亮度命令；HBM/AOD/FOD 的 mi 逻辑上游无对应，
  需取舍或自研）。
- 未验证：面板厂商/IC 型号（k8/42 02 0a 为代号）、
  bootloader 选板与 default-panel 实际行为、120Hz 切换命令
  在上游框架下的等价实现。

### 5. 显示 DRM / DPU / DSI

- 原厂 DT：`DT/display/lahaina-sde-common.dtsi:4`
  `mdss_mdp: qcom,mdss_mdp@ae00000`；
  `DT/display/lahaina-sde-display-common.dtsi:268-289`
  `sde_dsi/sde_dsi1: qcom,dsi-display`（primary/secondary）；
  odin 禁用 sde_dp、sde_dsi1、msmhdcp（odin:417-427），
  `&mdss_mdp/connectors` 只挂 sde_dsi 等（odin:429-432），
  显示供电 fixed regulator gpio42/83（odin:36-52）。
- 原厂驱动：`V/techpack/display/msm/`（msm_drv.c/sde/dsi/dp +
  mi_disp），vendor_boot 中以 `msm_drm.ko` 独立模块形式存在
  （阶段 2 实测）。
- 上游 7.3：有。sm8350.dtsi 含 `qcom,sm8350-mdss`（:2836）、
  `qcom,sm8350-dpu`（:2870）、`qcom,sm8350-dsi-ctrl`×2（:3038/3137）、
  `qcom,sm8350-dsi-phy-5nm`×2、`qcom,sm8350-dp`；
  驱动 `U/drivers/gpu/drm/msm/`（msm_mdss.c、disp/dpu1/
  catalog/dpu_7_0_sm8350.h 含 DSC cfg、dsi/phy/dsi_phy.c）。
- 难度：**低**（SoC 侧 DT 已在 sm8350.dtsi，板级只需启用
  mdss/dpu/dsi0/phy0、供电与 panel 引用；难点在 #4 面板本身）。
- 未验证：DP/HDCP 在 odin 上原厂禁用，上游启用与否属产品决策；
  splash/连续显示（cont_splash）与 bootloader 帧缓冲衔接。

### 6. GPU Adreno 660（freedreno）

- 原厂 DT：`DT/lahaina-gpu.dtsi:19-48` `msm_gpu: qcom,kgsl-3d0@3d00000`，
  `qcom,chipid = <0x06060000>`（A660），v1 pwrlevels 顶档
  710 MHz（:178）；`lahaina-v2-gpu.dtsi` speed-bin 表顶档
  840 MHz（个别 bin 900 MHz）。出厂固件多 base 选板结论见
  stage02 §8.3（888 Plus 应落 v2/v2.1 表，实机未验证）。
- 原厂驱动：`V/drivers/gpu/msm/`（kgsl 全套）。
- 上游 7.3：有。sm8350.dtsi:2042 `qcom,adreno-660.1` +
  `qcom,adreno-gmu-660.1` + gpucc + adreno-smmu；
  驱动 `U/drivers/gpu/drm/msm/adreno/a6xx_catalog.c`
  含 a660 条目（:1023 起，固件名 a660_sqe.fw/a660_gmu.bin/
  a660_zap.mdt|.mbn）。
- 难度：**低**（DT 节点上游已有，板级基本无需改；
  依赖 zap/GMU/SQE 固件文件，来源与分发方式需确认）。
- 未验证：888 Plus 的 GPU speed-bin 与 840/900 MHz 档在
  上游 OPP 表中的对应关系、zap 固件签名校验行为。

### 7. 充电/电量基本面（pmic-glink / ADSP charger_pd）

- 原厂 DT：`DT/lahaina.dtsi:5563-5586` `qcom,pmic_glink`
  （`compatible = "qcom,pmic-glink"`，channel
  `PMIC_RTR_ADSP_APPS`，protection-domain
  `tms/servreg` + `msm/adsp/charger_pd`），子节点
  `battery_charger: qcom,battery-charger`（:5569-5570）、
  `qcom,ucsi-glink`、`altmode: qcom,altmode-glink`（见 #33）；
  common:199-202 给 battery_charger 加
  `qcom,thermal-mitigation = <3000000 1500000 1000000 500000>` 与
  `qcom,wireless-fw-name = "idt9412.bin"`；
  odin:462-465 加 `mi,support-wireless`、`mi,support-2s-charging`
  （见 #8）。即充电控制在 ADSP charger_pd，AP 侧只是
  glink 通道 + power_supply 上报，无本地 SMB 充电 IC 节点。
- 原厂驱动：`V/drivers/power/supply/qti_battery_charger.c`
  （:5792 `.compatible = "qcom,battery-charger"`，读
  wireless-fw-name/thermal-mitigation/mi 标志 :5465-5524）+
  `V/drivers/soc/qcom/pmic_glink.c:782`。
  树内另有 qpnp-smb5 等本地充电驱动，但 odin DT 无对应节点，
  不应假设其参与 odin 充电路径。
- 上游 7.3：有对应框架。`U/drivers/soc/qcom/pmic_glink.c:410`
  `qcom,pmic-glink`；`U/drivers/power/supply/qcom_battmgr.c`
  含 SM8350 variant（:25、sm8350_bat_prop_map :429，
  且未匹配 compatible 时 fallback 到 SM8350 :1648/1686）；
  参考 DT `sm8350-hdk.dts:41-42`
  `compatible = "qcom,sm8350-pmic-glink", "qcom,pmic-glink"`。
  但上游无 `qcom,battery-charger` 子节点驱动、
  无 thermal-mitigation/mi 属性处理。
- 难度：**中**（pmic-glink + battmgr + ucsi_glink 可拼出
  基本电量/充电状态/PD；小米私有属性与限流策略需适配或放弃）。
- 未验证：ADSP charger_pd 固件在 7.3 下的服务注册/PDR 行为、
  battmgr 的 SM8350 属性映射与 odin ADSP 固件版本是否匹配。

### 8. 无线充 idt9412 + 2S 充电

- 原厂 DT：仅字符串/标志证据——`qcom,wireless-fw-name =
  "idt9412.bin"`（common:201）、`mi,support-wireless` +
  `mi,support-2s-charging`（odin:463-464）、无线充热区
  wireless_therm（odin:632）。**DT 无 idt9412 芯片节点、
  无 bq2597x 节点**（本次全 DT 仓库 grep `bq2597` 无命中，
  与旧报告一致）；电荷泵/无线充 RX 器件不在 DT 表达。
- 原厂驱动：`V/drivers/power/supply/qti_battery_charger.c`
  内 wireless 固件推送逻辑（wireless_fw_send_firmware :1953
  起，经 glink 把 idt9412.bin 推给 ADSP/充电侧校验更新）；
  V 树内 grep `idt9412`/`bq2597` 驱动文件无命中
  （idt9412 仅以 DT 属性字符串形式被 qti_battery_charger 读取）。
- 上游 7.3：无 idt9412、无 2S/小米无线充逻辑。
  注意 `U/drivers/power/supply/bq25980_charger.c` 支持
  ti,bq25975（:1278），与传闻的 bq2597x 不是同一证据，
  且 odin 无此节点，不得据此声称已支持。
- 难度：**极高**（无线充/快充的实际控制在 ADSP 固件 +
  板上未在 DT 表达的器件；AP 侧只有固件推送与状态上报，
  闭源依赖）。
- 未验证：idt9412 固件文件来源、2S 电池/电荷泵具体器件型号、
  无线充功率协商路径。查不到写未证实，不臆造型号。


### 9. 音频功放 cs35l41 ×2

- 原厂 DT：`DT/odin-sm8350.dtsi:179-221` `&qupv3_se8_i2c` 下
  `cs35l41_1: cs35l41@40`（RCV，irq gpio31）与
  `cs35l41_2: cs35l41@42`（SPK，irq gpio116，
  `cirrus,right-channel-amp`、spksw gpio35），
  `compatible = "cirrus,cs35l41"`，共用 reset gpio78，
  boost 参数 4000mA/1000nH/15uF。注意第二颗无显式
  `status = "ok"`（默认启用）；地址 0x40/0x42 与 sagami 的
  0x40/0x41 不同，勿照抄参考板。
  属性写法为 vendor 风格 `cirrus,gpio-config2 { cirrus,gpio-src-select }`。
- 原厂驱动：`V/techpack/audio/asoc/codecs/cs35l41/`。
- 上游 7.3：有。`U/sound/soc/codecs/cs35l41-i2c.c:66`
  `.compatible = "cirrus,cs35l41"`（+ cs35l41.c/lib）；
  sagami 已有双 cs35l41 板级示例（i2c11，属性写法为上游风格
  `cirrus,gpio2-src-select`/`cirrus,gpio2-output-enable`）。
- 难度：**低**（DT 属性名翻译 + 地址/irq/reset 按 odin 实测填；
  功放 DSP 固件/校准数据依赖另计，未证实）。
- 未验证：cs35l41 的 wmfw 校准/保护固件在上游驱动下的加载需求。

### 10. 音频 codec / 声卡（wcd938x + bolero + lahaina machine）

- 原厂 DT：`DT/odin-audio-overlay.dtsi` 引入
  `lahaina-audio-overlay.dtsi`；声卡 `&lahaina_snd`
  `qcom,model = "lahaina-mtp-snd-card"`（odin-audio:17），
  routing 含 AMIC1-5/DMIC0-5/HPH/AUX，`qcom,wsa-max-devs = <0>`，
  WSA macro/DMIC/SWR haptics 全部 disabled（odin-audio:74-121），
  `&bolero/qcom,num-macros = <3>`，`&wcd938x_codec`
  micbias 2.75V×4（odin-audio:128-133），`&fsa4480` 见 #33。
  SoC 侧 `DT/lahaina-audio.dtsi`：`qcom,q6core-audio`（:15）、
  `qcom,bolero-codec`（:61）、`qcom,lahaina-asoc-snd`（:93）、
  `qcom,fsa4480-i2c`（:203）；lahaina-audio-overlay 含
  va/tx/rx-macro、`qcom,wcd938x-codec`（:183）与
  wcd938x tx/rx slave、swr-dmic 等。
- 原厂驱动：`V/techpack/audio/`（asoc/lahaina.c:7645
  `.compatible = "qcom,lahaina-asoc-snd"`、codecs/bolero/、
  codecs/wcd938x/、dsp/ipc 等整套 QDSP6 音频栈）。
- 上游 7.3：部分有。`U/sound/soc/codecs/wcd938x.c` +
  `wcd938x-sdw.c`（SoundWire codec 驱动存在）；
  `U/sound/soc/qcom/qdsp6/` 有 q6afe/q6asm/q6adm/q6core/
  q6routing/audioreach 等；sm8350.dtsi 的 adsp-pas 节点下有
  `qcom,apr-v2`/`qcom,q6core`/`qcom,q6afe`/`qcom,q6asm`/
  `qcom,q6adm` 子节点（:1930-1999）。
  但上游**无 bolero**（文件名 grep 无命中）、**无 sm8350/lahaina
  machine 驱动**（sound/soc/qcom 下 grep sm8350/lahaina 无命中，
  最接近的是 sm8250.c/sc8280xp.c），无 `qcom,lahaina-asoc-snd`。
- 难度：**高**（wcd938x+qdsp6 框架可复用，但 LPASS bolero
  macro 与 machine/routing 需移植或重写；ADSP 音频固件与
  topology/校准数据为闭源依赖，完整通话/录音路径未证实）。
- 未验证：bolero 在上游是否有等价物（本次 grep 结论为无）、
  ADSP 固件版本与上游 qdsp6 驱动的 APR 协议兼容性。

### 11. 相机（4 路 sensor + ISP 栈）

- 原厂 DT：`DT/camera/odin-sm8350-camera-sensor.dtsi` 通用节点：
  `qcom,camera-flash`×3（cell 0/1/2，label 分别
  led_flash_wide/ultra/tele5x，:93-117）、`qcom,cam-res-mgr`、
  `qcom,eeprom`×4、`qcom,actuator`×2（wide/tele5x）、
  `qcom,ois`×2（wide/tele5x）、`qcom,cam-sensor`×4
  （cell-index 0=wide/1=front/2=ultra/3=tele5x，
  分布在 cam_cci0/cci1，csiphy-sd-index 1/5/3/4，
  含 sensor-position roll/pitch/yaw 与 eeprom/actuator/ois/
  flash 引用，:281-577）；多路 regulator-fixed 相机供电
  （wide/front/ultra/tele5x vana/dvdd，:119-188）。
  **具体传感器型号不在 DT**（无 sensor-name，本次 grep 确认），
  靠 EEPROM/用户态识别。SoC 侧 `DT/camera/lahaina-camera.dtsi`
  含 `qcom,cci`×2、`qcom,csiphy-v1.2.3`×多路、
  `qcom,cam-isp`/`vfe580`/`csid580`/`cam-icp`/`cam-ipe`/
  `cam-bps`/`cam-jpeg`/`cam-cpas` 等整套 ISP 节点。
- 原厂驱动：`V/techpack/camera/`（drivers/cam_sensor_module/
  cam_sensor/cam_sensor_dev.c、cam_cci/cam_cci_dev.c、
  cam_csiphy/ 等匹配上述 compatible）。
- 上游 7.3：无 sm8350 相机支持。`U/drivers/media/platform/qcom/`
  只有 camss/iris/venus；camss 的 compatible 表
  （camss.c:5748-5765）含 sm8250/sm8550/sm8650 等，
  **无 sm8350-camss**；sm8350.dtsi 内 grep camss/cci 无节点。
  上游有 i2c-qcom-cci 与 v4l2-cci 框架、众多 sensor 驱动，
  但无本机 sensor 型号证据可对应。
- 难度：**极高**（techpack camera 整栈 + 闭源 sensor 库/
  HAL/tuning；上游路线需新写 sm8350 camss 资源表 + 逐 sensor
  驱动，且型号未知）。
- 未验证：四颗 sensor 具体型号、OIS/actuator 型号、
  EEPROM 内容。查不到写未证实。

### 12. UWB NXP SR100

- 原厂 DT：`DT/odin-sm8350.dtsi:62-80` `&qupv3_se10_spi/sr100@0`，
  `compatible = "nxp,sr100"`，SPI 20 MHz，irq gpio67、
  ce gpio163、ri gpio164。
- 原厂驱动：`V/drivers/uwb-sr100/`（sr100.c:1125
  `.compatible = "nxp,sr100"`，misc 字符设备 :998）。
- 上游 7.3：无 sr100（文件名/compatible grep 无命中；
  上游 uwb 栈与此 vendor 字符设备接口无关）。
- 难度：**高**（单驱动移植；上层 UWB HAL/测距栈为闭源，
  内核通道通了不等于功能可用）。
- 未验证：SR100 固件加载方式与用户态依赖。

### 13. NFC

- 原厂 DT：`DT/xiaomi-sm8350-common.dtsi:16-38`
  `&qupv3_se15_i2c/sn-nci@28`，`compatible = "qcom,sn-nci"`，
  irq gpio87、ven gpio62、firm gpio86、clkreq gpio63，
  I2C 1 MHz。注意节点在 common 而非 odin 文件（六板共用定义）。
- 原厂驱动：`V/drivers/nfc/qti/`（nfc_i2c_drv.c/h，
  nfc_i2c_drv.h:10 `NFC_I2C_DRV_STR "qcom,sn-nci"`，
  另有 nfc_i3c 变体；字符设备式 vendor 接口）。
- 上游 7.3：无 `qcom,sn-nci`。`U/drivers/nfc/nxp-nci/i2c.c:360`
  只有 `nxp,nxp-nci-i2c`（标准 NCI 栈），与本机控制器
  协议/固件下载方式是否兼容未证实，不能假设改 compatible 即可。
- 难度：**高**（移植 qti vendor 驱动，或评估 nxp-nci 适配；
  NFC HAL 为闭源依赖）。
- 未验证：NFC 控制器具体型号（sn-nci 为高通命名，
  DT 未给芯片型号）、安全元件连接方式。

### 14. 马达 AW8697（及 PM8350B hv-haptics 并存问题）

- 原厂 DT：`DT/odin-sm8350.dtsi:223-358`
  `&qupv3_se6_i2c/aw8697_haptic@5A`，
  `compatible = "awinic,aw8697_haptic"`，reg 0x5a，
  reset gpio155、irq gpio119，RAM 模式、f0 预设 1700、
  大量 vib_* 校准参数与 wf_* 波形表（:225-358）。
  同时 common:145-147 把 `&pm8350b_haptics`
  （`qcom,hv-haptics@f000`，pm8350b.dtsi:56-68 原为 disabled）
  置为 ok——合并 DT 中两条 haptics 路径同时启用，
  实际使用哪条未证实（见 §5 纠正 7）。
  另 odin:364 pinctrl 节点有拼写错误 `unction = "gpio"`
  （应为 function），原厂 DT 本身的瑕疵，移植时勿照抄。
- 原厂驱动：`V/drivers/input/misc/aw8697_haptic/`
  （aw8697.c:4827 `.compatible = "awinic,aw8697_haptic"`）；
  hv-haptics 侧为 `V/drivers/input/misc/qcom-hv-haptics.c`。
- 上游 7.3：无 aw8697。仅 `U/drivers/input/misc/aw86927.c:864`
  `awinic,aw86927`（不同芯片）；无 qcom hv-haptics。
- 难度：**高**（vendor 驱动移植；波形/校准参数在 DT 中齐全，
  是少数参数证据完整的 vendor 外设）。
- 未验证：aw8697 与 pm8350b_haptics 实际启用关系、
  LRA 谐振校准流程。

### 15. 红外 IR

- 原厂 DT：`DT/odin-sm8350.dtsi:716-724`
  `&qupv3_se2_spi/ir-spi@0`，`compatible = "ir-spi"`，
  SPI 19.2 MHz。
- 原厂驱动：`V/drivers/media/rc/ir-spi.c:278`
  `{ .compatible = "ir-spi" }`。
- 上游 7.3：有同名文件但 compatible 不同——
  `U/drivers/media/rc/ir-spi.c:171` `{ .compatible = "ir-spi-led" }`
  （rc-core 框架相同）。
- 难度：**中**（DT 改 compatible 并核对属性/时序，
  或给上游驱动加匹配；属框架内适配）。
- 未验证：红外发射器件型号与载波参数是否与上游 ir-spi-led 假设一致。

### 16. WLAN QCA6490（qcacld-3.0 / CNSS2）

- 原厂 DT：`DT/lahaina.dtsi:5379-5411`
  `wlan: qcom,cnss-qca6490@b0000000`，
  `compatible = "qcom,cnss-qca6490"`，wlan-en gpio64、
  bt-en gpio65、sw-ctrl gpio153，`qcom,wlan-rc-num = <0>`
  （PCIe RC0），cnss-enable-self-recovery，多路电源轨；
  `cnss_pci` 节点 memory-region 指向 cnss_wlan_mem 20MiB
  （lahaina.dtsi:5725-5728）；蓝牙节点见 #17。
- 原厂驱动：两层——`V/drivers/net/wireless/cnss2/`
  （main.c:3132 `.compatible = "qcom,cnss-qca6490"`，
  平台/电源/PCIe 注册）+ `WLAN/qcacld-3.0/`
  （core/pld/src/pld_pcie.c:652 `cnss_wlan_register_driver()`，
  版本 cld3 5.1.0.22C / cmn 5.1.1.17I，
  qca-wifi-host-cmn/VERSION.txt 实测；
  configs/default_defconfig 以 CONFIG_CNSS_QCA6490 选
  qca6490 HAL 与 fw-api/hw/qca6490/v1 头文件）。
- 上游 7.3：无 CNSS2、无 qcacld。ath11k 不支持 QCA6490：
  `U/drivers/net/wireless/ath/ath11k/core.h:146-155` 硬件枚举
  只有 IPQ8074/QCA6390/IPQ6018/QCN9074/WCN6855/WCN6750/
  IPQ5018/QCA2066/QCA6698AQ，pci.c 设备 ID 表只有
  0x1101/0x1103/0x1104。注意 ath11k core.c:1056 的
  `qcom,qcs6490-rb3gen2` 是 QCS6490 SoC 板名，
  与 QCA6490 WiFi 芯片无关，勿误判为已支持。
- 难度：**极高**（cnss2+qcacld 整栈跨版本移植量巨大，
  或为 ath11k 新增 QCA6490 支持需芯片级资料；
  固件为闭源）。
- 未验证：QCA6490 的 PCIe device ID、固件文件清单与加载路径、
  校准数据（board data）来源。

### 17. 蓝牙 QCA6490

- 原厂 DT：`DT/lahaina.dtsi:5643-5665`
  `bluetooth: bt_qca6490`，`compatible = "qcom,qca6490"`，
  tcs_cmd reg、bt-reset gpio65、wl-reset gpio64、
  sw-ctrl gpio153、多路 bt 电源轨；
  另有 slimbus `qcom,btfmslim_slave`（lahaina.dtsi:623-627，
  注释为 QCA6490 的 Slimbus slave，用于音频）。
  DT 未表达蓝牙主机传输（UART 等）连接方式（未证实）。
- 原厂驱动：`V/drivers/bluetooth/btpower.c:163/178`
  `qcom,qca6490` 电源管理 + hci_qca/btqca 传输层。
- 上游 7.3：`U/drivers/bluetooth/hci_qca.c:2809-2818`
  compatible 表含 qca2066/6174/6390/9377/wcn3950/3988/3990/
  3991/3998/6750-bt，**无 qca6490-bt**；无 btpower 等价物。
- 难度：**高**（电源时序 + hci_qca 新增 SoC 类型适配；
  固件下载/校准为闭源依赖）。
- 未验证：蓝牙传输接口（UART 引脚/波特率）、固件文件名。

### 18. USB（dwc3 + PHY）

- 原厂 DT：`DT/lahaina-usb.dtsi:6-82` `usb0: ssusb@a600000`
  `compatible = "qcom,dwc-usb3-msm"` + 子节点
  `dwc3@a600000` `snps,dwc3`；PHY 有
  `qcom,usb-hsphy-snps-femto`（usb2_phy0）、
  `qcom,usb-ssphy-qmp-dp-combo`、`qcom,usb-ssphy-qmp-v2`。
  但 common:175-197 的板级覆盖把 usb1、usb_qmp_dp_phy、
  usb2_phy1、usb_qmp_phy 全部 disabled，usb0 的 dwc3
  改为 `usb-phy = <&usb2_phy0>, <&usb_nop_phy>` 且
  `maximum-speed = "high-speed"`——即原厂 DT 只启用
  USB2.0 HS，USB3/DP 未启用（见 §5 纠正 5）。
  odin:450-460 给 usb2_phy0 加小米工厂模式 PHY 参数覆盖。
  extcon 节点见 #31，UCSI/altmode 见 #33。
- 原厂驱动：V 树 dwc3/phy-qcom-usb-hs 等（高通 msm 变体）。
- 上游 7.3：有。sm8350.dtsi 含 `qcom,sm8350-dwc3`×2
  （:2621/2698）、`qcom,sm8350-usb-hs-phy`、
  `qcom,sm8350-qmp-usb3-dp-phy`、`qcom,sm8350-qmp-usb3-uni-phy`，
  驱动在 `U/drivers/usb/dwc3/` 与
  `U/drivers/phy/qualcomm/phy-qcom-qmp-usb*.c`/
  `phy-qcom-usb-hs.c`；mtp/hdk/sagami 均有启用示例
  （sagami 只启用 usb_1 一路，peripheral 模式）。
- 难度：**低**（按原厂证据先启用 HS 一路；USB3/DP 是否
  硬件可用未证实，不应因 SoC 支持就默认启用）。
- 未验证：odin 的 USB3/DP 引脚实际连接、Type-C 方向/角色切换
  与 fsa4480/UCSI 的配合细节。

### 19. UFS

- 原厂 DT：`DT/lahaina.dtsi:3064-3065` `ufshc_mem: ufshc@1d84000`
  `compatible = "qcom,ufshc"`；common:108-142 覆盖
  `&ufsphy_mem` `compatible = "qcom,ufs-phy-qmp-v4-lahaina"`
  并启用 ufshc（供电 pm8350_l5/l6/l7/l9、spm-level 3）；
  sdhc_2 disabled（无 SD 卡，common:89-106）。
  fstab 中 vendor 分区 UFS 路径写死在 lahaina.dtsi（旧报告已记）。
- 原厂驱动：`V/drivers/scsi/ufs/ufs-qcom.c` +
  `V/drivers/phy/qualcomm/phy-qcom-ufs-qmp-v4-lahaina.c`。
- 上游 7.3：有。sm8350.dtsi:1739 `qcom,sm8350-ufshc`、
  :1791 `qcom,sm8350-qmp-ufs-phy`（默认 disabled，
  板级启用）；驱动 `U/drivers/ufs/host/ufs-qcom.c` +
  `U/drivers/phy/qualcomm/phy-qcom-qmp-ufs.c`；
  sm8350-mtp.dts:319-332、sm8350-hdk.dts:826-839 均启用
  ufs_mem_hc/phy。注意 sagami 有
  `/* BIG WARNING! DO NOT TOUCH UFS, YOUR DEVICE WILL DIE! */`
  并禁用 UFS（sagami.dtsi 尾部）——那是 Sony 板的特定警告，
  不能直接推及 odin，但提示 UFS 启用需谨慎核对供电/时序。
- 难度：**低**（DT 启用 + 供电照原厂证据填）。
- 未验证：UFS 器件型号/gear、ICE 内联加密与上游
  ufshcd-crypto 的配合、 RPMB/回放保护用户态依赖。

### 20. 传感器（SSC / SLPI）

- 原厂 DT：odin/common 板级链**无任何离散传感器节点**
  （本次 grep sensor/als/prox/accel/gyro/magnet/imu/tof
  仅命中相机 include、thermal-sensors 与
  `pm8350b_rear_tof_therm` ADC 通道标签 odin:488-490/549——
  那是热敏电阻通道名，不构成 ToF 传感器实装证据）。
  SoC 侧 `DT/lahaina.dtsi:5217-5218`
  `ssc_sensors: qcom,msm-ssc-sensors`，firmware-name `slpi`，
  status ok；传感器实际挂在 SLPI/SSC 协处理器下，
  AP 侧 DT 不枚举。
- 原厂驱动：`V/drivers/soc/qcom/sensors_ssc.c:421`
  `{.compatible = "qcom,msm-ssc-sensors"}`。
- 上游 7.3：无 msm-ssc-sensors（drivers 内 grep 无命中）；
  只有 slpi-pas remoteproc + fastrpc 框架
  （sm8350.dtsi:2269-2338）。
- 难度：**极高**（传感器清单/校准在 SLPI 固件与闭源
  sensor HAL/配置中；AP 内核移植 sensors_ssc 只是通道）。
- 未验证：传感器具体清单与型号（加速度/陀螺/磁力/光感/
  距离/气压等均未证实，不臆造）。

### 21. PMIC 家族 + PM8008

- 原厂 DT：`DT/lahaina-pmic-overlay.dtsi:4-9` include
  pmk8350/pm8350/pm8350c/pm8350b/pmr735a/pmr735b 六个 dtsi，
  各为 `qcom,spmi-pmic` 子树：pmk8350 含
  `qcom,qpnp-power-on`×2、`qcom,spmi-adc7`、`qcom,adc-tm7`、
  `qcom,spmi-sdam`×多路、`qcom,pmk8350-gpio`、`qcom,pmk8350-rtc`；
  pm8350/pm8350b/pm8350c/pmr735a/b 含 `qcom,spmi-temp-alarm`、
  各自 gpio；pm8350b 另有 `qcom,bcl-v5`、`qcom,msm-bcl-soc`、
  `qcom,hv-haptics`（#14）、`qcom,qpnp-amoled-regulator`、
  `qcom,amoled-ecm`（common:149-156 给其 display-panels 列表，
  含 sw43404/r66451 等非 k8 面板，属共用定义残留）；
  pm8350c 另有 `qcom,pwm-lpg`×2、`qcom,tri-led`、
  `qcom,bcl-v5`、`qcom,pm8350c-flash-led`（#34）。
  相机供电 PM8008：lahaina-pmic-overlay:62-194，
  `&qupv3_se13_i2c` 下 `pm8008i@8/@9` `qcom,i2c-pmic` +
  `qcom,pm8008-chip`/`qcom,pm8008-regulator`（L1I-L7I 等），
  另有一组 pm8008（:164-194）。common:317-331 还覆盖
  `&pmk8350/pon_hlos@1300` 电源键/复位键时序。
  即 PMIC population 已由原厂 DT 证实，阶段 3 骨架注释
  「PMIC dtsi 因 population 未确认而省略」的前提已不成立
  （见 §5 纠正 1；本任务不改骨架，仅记录）。
- 原厂驱动：V 树 spmi/qpnp 系列（regulator/gpio/pon/rtc/
  adc/bcl/amoled/haptics 等分散在 drivers 各子系统）。
- 上游 7.3：有六个同名 PMIC dtsi
  （`U/arch/arm64/boot/dts/qcom/pm8350*.dtsi` 等），
  compatible 为上游风格：`qcom,pm8350`+`qcom,spmi-pmic`、
  `qcom,pm8350-gpio`+`qcom,spmi-gpio`、`qcom,spmi-temp-alarm`、
  pmk8350 的 `qcom,pmk8350-pon`/`-pwrkey`/`-resin`、
  `qcom,spmi-adc7`、`qcom,spmi-adc-tm5-gen2`（原厂为 adc-tm7，
  命名/代际不同需核对）、`qcom,pmk8350-rtc`、`qcom,spmi-sdam`、
  pm8350c 的 `qcom,pm8350c-flash-led`+`qcom,spmi-flash-led`、
  `qcom,pm8350c-pwm`；PM8008 有
  `U/drivers/mfd/qcom-pm8008.c` +
  `U/drivers/regulator/qcom-pm8008-regulator.c`。
  sagami 已完整启用六 PMIC + RPMH regulator 定义
  （pm8350/pm8350c/pmr735a rpmh-regulators），可作板级模板。
  上游无 bcl-v5/msm-bcl-soc、qpnp-amoled/amoled-ecm、
  hv-haptics（文件名 grep 无命中）。
- 难度：**中**（主体 DT 照 sagami 模板 + 原厂供电数值填；
  BCL/amoled-ecm/hv-haptics 三个子功能上游缺失，
  需取舍或移植）。
- 未验证：各路 regulator 电压/模式与 odin 实板的一一对应
  （需逐路核对原厂 lahaina-regulators.dtsi 与上游 rpmh 定义）、
  adc-tm7 与 adc-tm5-gen2 的兼容性。

### 22. Thermal

- 原厂 DT：`DT/lahaina-thermal.dtsi` 49 个 zone
  （cpu/gpu/nsp/pop-mem step + 一整套 *-usr user_space +
  mx/cx policy-engine），compatible 集合含 `qcom,sdpm`、
  `qcom,policy-engine`、`qcom,ddr-cooling-device`、
  `qcom,cpu-isolate`、`qcom,cpu-hotplug`、
  `qcom,msm-hw-limits`、`qcom,cc-cooling-devices`；
  传感器 `tsens0/1` `qcom,tsens24xx` @0xc222000/0xc223000
  （lahaina.dtsi:4178-4202）。
  `lahaina-thermal-overlay.dtsi` 补板级 zone/cooling-maps
  （pm8350b/c BCL、pmic tz、xo-therm 等）；
  odin:586-707 新增 8 个 user_space 板级热区
  （flash/quiet/modem1_pa0/wireless/wifi/xo/cpu/conn_therm，
  trip 125°C，传感器为 pmk8350_adc_tm 各 ADC 通道，
  VADC 通道定义 odin:467-585），
  `thermal-message/board-sensor = "VIRTUAL-SENSOR0"` 与
  `thermal-screen/panel = <&dsi_k8...>`（odin:726-733）。
- 原厂驱动：`V/drivers/thermal/`（msm-tsens.c + qcom/tsens-*.c
  及 policy-engine/BCL 等 vendor 驱动）。
- 上游 7.3：有 tsens 与 thermal-zones 框架——
  sm8350.dtsi:3273/3284 `qcom,sm8350-tsens`+`qcom,tsens-v2`×2、
  :3825 `thermal_zones`；驱动 `U/drivers/thermal/qcom/tsens-v2.c`
  等、spmi-temp-alarm、spmi-adc-tm5。
  无 policy-engine/sdpm/cpu-isolate/hw-limits 等 vendor
  cooling 设备（compatible grep 无对应驱动证据）。
- 难度：**中**（tsens + 基本 zone/cooling 可用上游框架重建；
  原厂 49+8 zone 的策略语义、user_space 热守护接口、
  BCL 限流需重新设计，不能照抄 DT）。
- 未验证：各热区 trip/cooling 在上游框架下的等价策略、
  电池/充电热限流与 #7/#8 的联动。

### 23. CPU cpufreq-hw

- 原厂 DT：`DT/lahaina.dtsi:2459-2478`
  `cpufreq_hw: qcom,cpufreq-hw`，
  `compatible = "qcom,cpufreq-hw-epss"`，
  reg 0x18591000/2000/3000 三个 freq-domain，
  `qcom,lut-row-size = <4>`、`qcom,skip-enable-check`，
  中断 GIC_SPI 30/31/19；CPU 4+3+1 三域映射
  （lahaina.dtsi:62-260）。DT 无 OPP/频率表，频率在硬件 LUT
  （与旧报告一致）。
- 原厂驱动：`V/drivers/cpufreq/qcom-cpufreq-hw.c:738`
  `.compatible = "qcom,cpufreq-hw-epss"`（+ debug 变体）。
- 上游 7.3：有。sm8350.dtsi:3803-3804
  `cpufreq_hw: cpufreq@18591000`
  `compatible = "qcom,sm8350-cpufreq-epss", "qcom,cpufreq-epss"`，
  CPU 节点已带 freq-domain 映射；
  驱动 `U/drivers/cpufreq/qcom-cpufreq-hw.c:441`
  `.compatible = "qcom,cpufreq-epss"`。
- 难度：**低**（上游 DT 已含节点，基本零板级工作）。
- 未验证：888 Plus 超大核频率上限（硬件 LUT，须实机 sysfs）、
  上游驱动对 epss LUT 的读取与原厂是否一致。

### 24. Modem + IPA

- 原厂 DT：modem 为 `DT/lahaina.dtsi:4433`
  `pil_modem: qcom,mss@8a800000`，firmware-name `modem`，
  memory-region pil_modem_mem 256MiB @0x8d000000；
  glink 边 `glink_modem/glink_adsp/glink_slpi/glink_cdsp`
  （lahaina.dtsi:4212-4388）含 qrtr/ds/ssr 通道；
  IPA 为 `ipa_hw: qcom,ipa@1e00000`
  `compatible = "qcom,ipa"`（lahaina.dtsi:4629-4630），
  `qcom,ipa-hw-ver = <19>` 注释 IPAv4.9，
  另有 `qcom,rmnet-ipa3`、`qcom,ipa_fws` pil、
  ipa-smmu ap/wlan/uc/11ad CB 等。
- 原厂驱动：modem 加载 `V/drivers/remoteproc/qcom_q6v5_mss.c`
  等 + soc/qcom pil/glink/ssr；IPA 为
  `V/techpack/dataipa/`（gsi/ipa 整栈）。
- 上游 7.3：有。sm8350.dtsi:2227 `mpss: remoteproc@4080000`
  `qcom,sm8350-mpss-pas`、:1836 `ipa: ipa@1e40000`
  `qcom,sm8350-ipa`（注意地址与原厂 ipa@1e00000 不同，
  以各自 DT 为准，移植时用上游节点）；
  驱动 `U/drivers/remoteproc/qcom_q6v5_mss.c`、
  `U/drivers/net/ipa/ipa_main.c:664`
  `.compatible = "qcom,sm8350-ipa"` 且有
  `data/ipa_data-v4.9.c`；sagami 已启用 mpss+ipa
  并给出固件路径示例（qcom/sm8350/Sony/sagami/modem.mbn、
  ipa_fws.mbn）。
- 难度：**中**（内核侧 remoteproc+IPA 框架齐全；
  modem 固件、rmtfs、QMI/rmnet 用户态与运营商配置为
  闭源/固件依赖，数据通路完整性未证实）。
- 未验证：odin modem 固件文件清单与加载路径、
  IPA 与 WLAN（#16）的 wdi 通路在 qcacld 缺席时的影响。

### 25. ADSP / CDSP / SLPI remoteproc

- 原厂 DT：pil 节点 + reserved-memory：
  pil_adsp_mem @0x86100000 57MiB、pil_slpi_mem
  @0x89a00000 21MiB、pil_cdsp_mem @0x8af00000 30MiB
  （lahaina.dtsi:349-364），firmware-name adsp/cdsp/slpi，
  glink 边与 fastrpc 节点（`qcom,msm-fastrpc-compute` 等
  lahaina.dtsi:3444-3638）、`qcom,cdsp-loader`。
- 原厂驱动：`V/drivers/remoteproc/qcom_q6v5_adsp.c`、
  `qcom_q6v5_pas.c`、`V/drivers/misc/fastrpc.c`、
  soc/qcom adsprpc/cdsprm 等。
- 上游 7.3：有。sm8350.dtsi:1891 `adsp: remoteproc@3000000`
  `qcom,sm8350-adsp-pas`（含 apr/q6 音频子节点与 fastrpc）、
  :2511 `cdsp` `qcom,sm8350-cdsp-pas`、:2269 `slpi`
  `qcom,sm8350-slpi-pas`；驱动 qcom_q6v5_adsp/pas、
  `U/drivers/misc/fastrpc.c`。注意上游 reserved-memory 中
  pil_slpi_mem @0x88200000、pil_cdsp_mem @0x89700000
  与原厂地址不同（见 §5 纠正 9），固件加载地址必须与
  实际固件/bootloader 预期核对，不能假设任一侧正确。
- 难度：**中**（remoteproc 框架齐全；各 DSP 固件文件、
  PDR 服务、音频/传感器/充电等上层栈分别见 #7/#10/#20）。
- 未验证：odin 各 DSP 固件版本与上游 pas 驱动的
  认证/加载兼容性、reserved-memory 地址差异的影响。

### 26. 视频编解码 iris / vidc

- 原厂 DT：lahaina.dtsi 尾部 include `lahaina-vidc.dtsi`
  （:3 `compatible = "qcom,msm-vidc", "qcom,lahaina-vidc"`）
  与 `lahaina-cvp.dtsi`（CVP 见 #27）。
- 原厂驱动：`V/techpack/video/`（msm/vidc，hfi_iris2 等）。
- 上游 7.3：有。sm8350.dtsi:2757
  `compatible = "qcom,sm8350-iris", "qcom,sm8250-venus"`，
  videocc-sm8350 时钟；驱动
  `U/drivers/media/platform/qcom/iris/`
  （iris_probe.c 匹配表含 `qcom,sm8250-venus` fallback，
  本次 grep 未见 sm8350-iris 专有条目，靠 fallback 匹配）。
- 难度：**低**（DT 节点上游已有，启用 + 固件路径；
  编解码能力以固件为准）。
- 未验证：iris 固件文件与 odin 原厂 vidc 固件的对应关系、
  4K/8K 等能力边界。

### 27. CVP / EVA

- 原厂 DT：`DT/lahaina-cvp.dtsi:8` `compatible = "qcom,msm-cvp", "qcom,lahaina-cvp"` +
  相机侧 `qcom,cam-a5`（lahaina-camera.dtsi:1766）、
  evass pil 节点（lahaina.dtsi 中 `qcom,firmware-name = "evass"`）。
- 原厂驱动：`V/drivers/media/platform/msm/cvp/` +
  `V/drivers/char/fastcvpd.c`。
- 上游 7.3：无 cvp（文件名 grep 仅 altera-cvp FPGA，
  无关）。
- 难度：**高**（vendor 驱动移植；上层计算机视觉栈闭源，
  若产品不需要可整体放弃——属可裁剪项）。
- 未验证：odin 实际使用 CVP 的功能清单。

### 28. PCIe

- 原厂 DT：lahaina-pcie.dtsi 定义 pcie0/1；
  odin:708-714 禁用 pcie1 与 pcie1_msi；
  pcie0 留给 WLAN（cnss_pci 挂 pcie0_rp，
  lahaina.dtsi:5725 起），wil6210 的 pcie-parent 指向
  pcie1（lahaina.dtsi:5667 起）与 odin 禁用 pcie1 矛盾
  （见 #32）。
- 原厂驱动：V 树 pcie-qcom 等。
- 上游 7.3：有。sm8350.dtsi:1518/1630
  `qcom,pcie-sm8350`×2 + qmp-gen3x1/x2 phy，
  驱动在 `U/drivers/pci/controller/dwc/` 高通变体。
- 难度：**低**（启用 pcie0 供 WLAN；但 WLAN 本体见 #16，
  PCIe 通了不等于 WiFi 可用）。
- 未验证：QCA6490 的 PCIe 链路训练/电源时序与 cnss2 的配合。

### 29. QUPv3 GENI（I2C/SPI/UART）

- 原厂 DT：lahaina-qupv3.dtsi 定义 qupv3_se0..se19 等；
  odin/common 实际启用：se2_spi=IR、se6_i2c=AW8697、
  se8_i2c=cs35l41、se10_spi=SR100、se11_spi=触控、
  se13_i2c=PM8008、se15_i2c=NFC（见各节）。
- 原厂驱动：V 树 geni i2c/spi/uart 驱动。
- 上游 7.3：有。sm8350.dtsi 三组 geniqup
  （qupv3_id_0/1/2），子节点命名 i2c0-i2c19/spi0-spi19/
  uart2/6/18，compatible `qcom,geni-i2c`/`qcom,geni-spi`/
  `qcom,geni-uart`，默认 disabled 板级启用；
  驱动 `U/drivers/soc/qcom/qcom-geni-se.c` + i2c/spi/serial
  geni 驱动。SE 编号与上游 i2cN/spiN 编号对应关系
  需逐路按地址核对（sagami 示例：cs35l41 在 i2c11、
  NFC 在 i2c15，与原厂 se15_i2c=NFC 的编号巧合一致，
  但不能假设全部一致）。
- 难度：**低**（逐路启用 + pinctrl；编号映射核对是主要工作）。
- 未验证：每一路 SE 的上游 label 对应表（移植时逐路做）、
  debug UART 路由（阶段 3 骨架已注明未确认）。

### 30. 时钟 / 互连 / pinctrl / SMMU / RPMH 等 SoC 基础设施

- 原厂 DT：lahaina.dtsi 及 include 的 regulators/pinctrl/
  smp2p/ion/smmu/pm/qupv3 等；tlmm pinctrl、rpmh-rsc
  @0x18200000、scm、cmd-db、smem 等。
- 原厂驱动：V 树 clk/qcom/*-lahaina.c（gcc/gpucc/videocc/
  dispcc/camcc/debugcc）、pinctrl-lahaina.c、
  interconnect/qcom/lahaina.c、llcc-lahaina.c 等。
- 上游 7.3：有对应物。`U/drivers/clk/qcom/gcc-sm8350.c`、
  `gpucc-sm8350.c`、`videocc-sm8350.c`，
  dispcc 在 `dispcc-sm8250.c:1249` 含 `qcom,sm8350-dispcc`
  匹配；**camcc 无 sm8350**（camcc-*.c 清单无 sm8350，
  与相机 #11 缺失一致）；`U/drivers/pinctrl/qcom/pinctrl-sm8350.c`、
  `U/drivers/interconnect/qcom/sm8350.c`、
  sm8350.dtsi 含 smmu-500、rpmh-rsc、cmd-db、smem、
  smp2p、ipcc、gpi-dma、llcc、pdc、aoss-qmp 等。
- 难度：**低**（SoC 骨架上游已备，板级 pinctrl 状态需
  按原厂 odin-pinctrl.dtsi 逐组翻译）。
- 未验证：odin-pinctrl 中各外设的 pin 配置与上游
  pinctrl-sm8350 的 function 命名对应。

### 31. 按键 / 霍尔 / extcon

- 原厂 DT：common:41-58 `gpio_keys`（volume_up，
  pm8350 gpio6，KEY_VOLUMEUP）；odin:12-20 在同一
  gpio_keys 下加 hall_key（tlmm gpio80，input-type 5、
  code 0）；common:59-71 `linux,extcon-usb-gpio`
  （vbus pm8350 gpio9、vbus-out gpio8）。
  电源键/复位键在 PMIC pon（#21）。
- 原厂驱动：V 树 gpio-keys/extcon 通用驱动。
- 上游 7.3：有 gpio-keys（sagami 已用）、extcon-usb-gpio。
- 难度：**低**。
- 未验证：hall_key 的 input 事件语义（code 0）在目标
  用户态的解释；音量下键位置（DT 未见，疑在 pon resin，
  common:317-331 的 pon 覆盖含 resin 中断，未证实）。

### 32. 60GHz wil6210

- 原厂 DT：`DT/lahaina.dtsi:5667-5686`
  `wil6210: qcom,wil6210`，原定义 `status = "disabled"`，
  pcie-parent 指向 pcie1、wigig-en gpio47；
  common:204-206 `&wil6210 { status = "ok"; }` 将其启用；
  但 odin:708-714 又禁用 pcie1/pcie1_msi。
  合并结果自相矛盾：节点 ok 但其 PCIe 父设备 disabled。
- 原厂驱动：`V/drivers/net/wireless/ath/wil6210/`。
- 上游 7.3：有 `U/drivers/net/wireless/ath/wil6210/`。
- 难度：**中**（驱动现成，但实装与否未证实；
  若未实装应保持 disabled 并删节点，避免误启用）。
- 未验证：odin 是否实装 60GHz 芯片（DT 证据矛盾，
  旧报告「wil6210 节点被启用」需按 §5 纠正 2 理解）。

### 33. USB-C 开关 fsa4480 + UCSI / altmode

- 原厂 DT：`DT/lahaina-audio.dtsi:202-203`
  `fsa4480: fsa4480@42` `compatible = "qcom,fsa4480-i2c"`，
  odin-audio:123-126 覆盖 pinctrl；sde_dp 的 dp-aux-switch
  指向 fsa4480（lahaina-sde.dtsi），但 odin 禁用 DP（#5）。
  UCSI/altmode 节点在 pmic_glink 下（lahaina.dtsi:5572-5586，
  见 #7），旧报告未记录（§5 纠正 6）。
- 原厂驱动：`V/drivers/soc/qcom/fsa4480-i2c.c`、
  `V/drivers/usb/typec/ucsi/ucsi_glink.c:643`
  `qcom,ucsi-glink`、`V/drivers/soc/qcom/altmode-glink.c:794`
  `qcom,altmode-glink`。
- 上游 7.3：部分有。`U/drivers/usb/typec/mux/fsa4480.c:338`
  `.compatible = "fcs,fsa4480"`（typec mux 框架，
  compatible 与原厂不同）；
  `U/drivers/usb/typec/ucsi/ucsi_glink.c:386`
  含 `qcom,sm8350-pmic-glink` 匹配；
  `U/drivers/soc/qcom/pmic_glink_altmode.c:565`
  只有 `qcom,sc8180x-pmic-glink`，无 sm8350 条目。
- 难度：**中**（fsa4480 改 compatible/属性适配 typec 框架；
  UCSI 可用；altmode 需给 pmic_glink_altmode 加 sm8350 适配，
  且 DP 本身原厂禁用，优先级低）。
- 未验证：fsa4480 在 odin 上的实际用途（USB-C 音频/DP
  切换，DT 证据指向两者但 DP 已禁用）。

### 34. 闪光灯 / LED

- 原厂 DT：pm8350c.dtsi:121 `qcom,pm8350c-flash-led`；
  common:159-173 启用 `&pm8350c_flash` 与三个
  `pm8350c_switch*`（led-mask 通道组合）；
  相机侧 `qcom,camera-flash`×3 见 #11；
  pm8350c 另有 pwm-lpg/tri-led（#21）。
- 原厂驱动：V 树 leds/qcom flash 与 techpack camera flash。
- 上游 7.3：有。pm8350c.dtsi:34
  `qcom,pm8350c-flash-led`+`qcom,spmi-flash-led`；
  `U/drivers/leds/flash/leds-qcom-flash.c:972`
  `.compatible = "qcom,spmi-flash-led"`。
- 难度：**低**（手电筒/闪光 LED 基本功能；相机闪光
  同步逻辑随 #11）。
- 未验证：三路 switch 的通道映射与实板 LED 布局对应。

### 35. 安全子系统（qseecom / spcom / spss）

- 原厂 DT：lahaina.dtsi 含 `qcom,qseecom`、`qcom,spcom`、
  `qcom,spss-utils`、spss/trustedvm/guestvm pil 节点、
  `qcom,msm-ssc-sensors`（#20）等。
- 原厂驱动：`V/drivers/misc/qseecom.c`、
  `V/drivers/soc/qcom/spcom.c`、`spss_utils.c`、
  `V/drivers/rpmsg/qcom_glink_spss.c`。
- 上游 7.3：仅 `U/drivers/firmware/qcom/qcom_qseecom.c`
  （UEFI secure app 接口，与原厂 qseecom 字符设备接口不同）；
  无 spcom/spss。
- 难度：**极高**（TEE/安全处理器为闭源栈；
  指纹 #3、支付/DRM 等功能依赖它）。
- 未验证：目标用户态对 TEE 的依赖清单。

## 3. 上游已有、可直接用的清单（低难度）

显示 DPU/DSI（#5）、GPU Adreno 660（#6）、cs35l41（#9）、
USB HS（#18）、UFS（#19）、cpufreq-hw（#23）、iris 视频（#26）、
PCIe（#28）、GENI QUP（#29）、SoC 基础设施（#30）、
按键/霍尔（#31）、闪光 LED（#34）。共 12 项。
共同点：sm8350.dtsi 已含 SoC 节点，板级工作以启用、
供电、pinctrl、属性翻译为主；固件文件（GPU zap、
iris、modem 等）仍需单独确认来源。

## 4. 难度汇总

- 低 12 项：#5 #6 #9 #18 #19 #23 #26 #28 #29 #30 #31 #34
- 中 9 项：#4 #7 #15 #21 #22 #24 #25 #32 #33
- 高 8 项：#1 #2 #10 #12 #13 #14 #17 #27
- 极高 6 项：#3 #8 #11 #16 #20 #35

合计 35 项，与 §1 总表一致。

最难的几项（极高）：相机整栈（#11）、WLAN QCA6490（#16）、
指纹（#3）、传感器 SSC（#20）、无线充/2S（#8）、
安全子系统（#35）——共同点是闭源 HAL/固件/TEE 依赖，
内核驱动移植只是其中一环，全功能不承诺（与阶段 0 评估一致）。

## 5. 本次实测对旧报告的纠正/补充

1. **上游 7.3.10 的 sm8350 支持比阶段 1 记录完整**。
   PROJECT_STATUS「camera/audio/wlan 无 sm8350 上游支持」
   需细化：camera 仍无 sm8350 camss（#11）；audio 有
   wcd938x/cs35l41/qdsp6/adsp-pas，但无 bolero 与
   lahaina machine（#9/#10）；wlan ath11k 仍不支持
   QCA6490（#16）。此外 IPA、iris、mpss/slpi/cdsp/adsp
   remoteproc、cpufreq-epss、thermal-zones、六个 PMIC dtsi、
   pmic_glink/battmgr（SM8350 fallback）/ucsi_glink
   （sm8350 匹配）在上游均已存在（#7/#21-#26/#33）。
   阶段 3 骨架注释称 PMIC population 未确认——原厂 DT
   已证实为 pmk8350+pm8350+pm8350b+pm8350c+pmr735a+pmr735b
   +PM8008i（#21），骨架可据此补 include（本任务不改骨架）。
2. **wil6210 并非简单「被启用」**：base 定义 disabled、
   common 置 ok、odin 又禁用其父设备 pcie1，合并 DT
   自相矛盾，实装未证实（#32）。旧报告 §7 表格
   「wil6210 节点被启用（是否实装未核实）」应按此理解。
3. **xiaomi_touch 不是两个节点**：odin 与 common 各一份
   同名定义，合并为同一节点（#2）。
4. **面板证据补充**：k8 节点无 compatible 属性；
   文件后半有 mi,* 覆盖与第二份 timings；
   common 亮度上限 4095 与 mi hbm 上限 2047 并存（#4）。
5. **USB 原厂只启用 HS**：common 将 usb0 限为
   maximum-speed high-speed + nop phy，QMP DP/uni PHY
   与 usb1 全 disabled；旧报告「usb0 ok」未指出
   USB3/DP 未启用（#18）。
6. **充电节点补充**：pmic_glink 下另有 ucsi-glink 与
   altmode-glink 节点，旧报告未记录（#7/#33）；
   bq2597x 在 DT 与 V 树驱动中均无命中（复核一致），
   上游 bq25980/bq25975 不是同一证据（#8）。
7. **马达双路径并存**：aw8697 与 pm8350b_haptics
   在合并 DT 中同时启用；odin pinctrl 有 `unction`
   拼写错误（#14）。
8. **传感器无离散节点**：rear_tof_therm 只是 ADC
   热敏通道标签，不构成 ToF 实装证据（#20）。
9. **reserved-memory 地址差异**：上游 pil_slpi_mem
   @0x88200000、pil_cdsp_mem @0x89700000 与原厂
   @0x89a00000/@0x8af00000 不同；IPA 地址上游
   @0x1e40000 与原厂 @0x1e00000 不同。移植时以
   上游 SoC 节点为准，但固件加载预期需核对（#24/#25）。
10. **cs35l41 细节**：第二颗功放无显式 status、
    地址 0x40/0x42（sagami 为 0x40/0x41），
    属性为 vendor 写法需翻译（#9）。
11. **相机 label 补充**：四路 sensor 的
    wide/front/ultra/tele5x 角色、csiphy 索引与
    actuator/ois 分布已逐项核对；型号仍不在 DT（#11）。

## 6. 未验证项汇总（跨条目）

- 全部条目均未实机验证；本表为静态源码证据。
- 固件文件清单与来源：触控 .ftb、GPU zap/gmu/sqe、
  modem/ipa_fws、adsp/cdsp/slpi、iris、WLAN/BT、
  idt9412.bin、cs35l41 校准、面板/相机 tuning。
- 闭源用户态依赖：指纹 HAL/TEE、相机 HAL、WLAN/BT HAL、
  sensor HAL、NFC HAL、UWB HAL、充电策略、mi_disp/
  xiaomi-touch 接口。
- bootloader 行为：default-panel 替换、多 base DTB 选板、
  reserved-memory 实际布局、AVB 校验（阶段 2 已记）。
- 具体型号未证实清单：触控 IC、指纹传感器、面板 IC、
  四颗相机 sensor、NFC 控制器、传感器清单、
  无线充/电荷泵器件、UFS 器件。查不到处均已标注，
  不臆造。
