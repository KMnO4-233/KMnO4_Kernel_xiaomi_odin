# 阶段 7：7.3 DTS 扩充（PMIC + 低难度节点）+ CNB 编译验证

日期：2026-12-26。边界：本机 + CNB 临时容器编译，未刷机、未接触实机。
**本阶段产物未验证启动，禁止 flash；实机测试只许 fastboot boot 且须按
flashing-guide 纪律另行确认。**

## 1. 基线与方法

- 上游 Linux v7.3.10，commit `ea5adf2e9e933a41805de530979d773340ee0cc0`
  （CNB 上重新克隆锁定并核对 commit 与本地一致）。
- 叠加 `patches/0001`（阶段 3 DTS 骨架）+ 新增
  `patches/0004-arm64-dts-qcom-odin-expand-pmic-low-difficulty-nodes.patch`，
  配置 `configs/odin-7.3.fragment`（本阶段追加新节点驱动内建项）。
- 证据来源：`docs/odin-peripheral-evidence.md`（35 项，低难度 12 项）+
  本次逐项复核原厂 DT（kernel_devicetree odin-r-oss，下称 DT/）与上游
  模板（sm8350-mtp.dts / sm8350-sony-xperia-sagami.dtsi）。
  原则：只加有原厂 DT / 上游 dtsi 证据的节点；数值冲突时原厂优先于
  参考板；无证据的值省略并在 DTS 注释与本文标注，不臆造。

## 2. 新增节点清单与证据

| 节点 | 证据 | 备注 |
|---|---|---|
| PMIC include ×6（pm8350/pm8350b/pm8350c/pmk8350/pmr735a/pmr735b） | DT/lahaina-pmic-overlay.dtsi:4-9 population 已证（证据 #21）；阶段 3 骨架「population 未确认」前提已不成立 | 含 temp-alarm、PMIC gpio、pon、vadc、rtc、sdam、flash/pwm 骨架 |
| rpmh regulators pm8350/pm8350c/pmr735a（apps_rsc） | 电压全部取 DT/lahaina-regulators.dtsi 原厂值；结构/parent supply 仿 sagami（同 PMIC 硅） | 与 sagami 差异 6 处均取原厂（s11 max 1012000、pm8350c_l3 3008000、l9 2960000–3008000、bob 3008000–3960000、pmr735a_s2 max 1020000、s3 min 2200000）；pm8350c_l11 按 odin 覆盖固定 3008000 boot/always-on（DT/odin-sm8350.dtsi:54-60） |
| vph_pwr fixed regulator 3.7V | 上游 mtp/sagami 模板 | 原厂 DT 无 vph 数值，标注为模板值非 odin 实测 |
| gpio-keys：volume_up（pm8350 gpio6）、hall_key（tlmm 80，type5/code0） | DT/xiaomi-sm8350-common.dtsi:41-58；DT/odin-sm8350.dtsi:12-20（#31） | pinctrl 状态省略（原厂 key_vol_up_default 不在 odin-pinctrl、PMIC gpio power-source 无证据）；hall 语义未验证；音量下位置未证实 |
| extcon-usb-gpio（vbus pm8350 gpio9 / out gpio8） | common:59-71（#31） | 原厂接在 disabled 的 usb1 上，故不接 usb_1，角色切换证据不完整 |
| display_prim_vddi/vddd fixed regulator（gpio42/83 boot-on） | DT/odin-sm8350.dtsi:36-52（#5） | 无 consumer，面板驱动前置 |
| pm8350c flash LED led-0（源 1+4）/led-1（源 2+3） | common:159-173 switch mask 9/6；DT/pm8350c.dtsi:120-210 单通道 flash 1500mA/torch 500mA/1280ms（#34） | 上游 binding 每 LED 最多 2 源，switch2（全通道 mask15）无等价物丢弃；led-max=2×500mA，flash-max 封顶 binding 上限 2A（低于原厂 2×1.5A，保守）；颜色无原厂证据，按 binding 示例 |
| pmk8350 RTC enable | 原厂 pmk8350-rtc（#21） | |
| pon pwrkey enable（KEY_POWER） | common:300-331 kpdpwr（#21/#31） | resin **不启用**：linux,code 无证据（疑音量下），上游驱动缺 code 默认 KEY_POWER 会误标 |
| GENI wrapper qupv3_id_0/1/2 + i2c8/i2c13/i2c15 | SE 编号按寄存器地址映射核对 DT/lahaina-qupv3.dtsi：se8=a80000=i2c8、se13=a94000=i2c13、se15=884000=i2c15（#29） | i2c13 仅开总线（PM8008 中难度，下阶段）；i2c15 仅开总线+原厂 1MHz（NFC 高难度） |
| cs35l41 ×2 @0x40/0x42（i2c8） | DT/odin-sm8350.dtsi:179-221：irq 31/116 LEVEL_LOW、reset 78、boost 4000/1000/15、asp-sdout-hiz 3、gpio2 src-select 原厂 4（sagami 为 2，原厂优先）（#9） | temp-warn/right-channel-amp/spksw/sound-name-prefix 无上游 binding 属性丢弃（右声道身份待声卡阶段）；无声卡（bolero/machine 缺失 #10），仅独立 probe；总线时钟原厂无证据，用驱动默认 |
| GPU enable（adreno-660.1） | 上游节点完整，OPP 顶档 840MHz 与实机 dtb_idx=0 的 LahainaP v2.1 一致（#6） | zap/GMU/SQE 固件分发未决，DRM_MSM 保持 =m，暂不能 probe |
| UFS host+phy enable | 供电 common:108-142：phy l5/l6、vcc l7≤800mA、vccq l9≤900mA（#19） | vdd-hba 原厂为 GDSC、上游已用 power-domains 表达，不加 supply；spm-level 等 vendor 属性丢弃；sagami 的 UFS 警告是 Sony 板特定、非 odin 证据，但首次实机启用仍须谨慎 |
| USB 主口 HS-only（usb_1 + dwc3 otg/high-speed + hsphy 供电 l5/pm8350c_l1/l2） | common:175-197 原厂只开 HS、禁 usb1/QMP DP/uni phy；DT/lahaina-usb.dtsi:118-140 hsphy 供电（#18） | 上游 usb_1 即原厂 usb0（dwc3@a600000/hsphy@88e3000）；QMP phy 与 usb_2 保持 disabled；USB3/DP 走线无证据不启用；小米工厂 PHY 参数 vendor 属性丢弃 |

继承 sm8350.dtsi 已启用、无需板级工作的低难度项：cpufreq-hw-epss（#23）、
tsens×2 + thermal zones（#22 基础面）、时钟/互连/pinctrl/SMMU/RPMH（#30）。

### 明确未加（及原因）

- 显示 mdss/dpu/dsi enable：面板 k8 无驱动（#4 中难度），无 panel 时
  enable 无收益，待 panel 驱动阶段一并加。
- PCIe0 enable：与 WLAN cnss2 电源时序绑定（#16/#28），WLAN 本体极高难度。
- iris 视频：odin 固件名无证据（#26）。
- PM8008 节点：中难度且无 consumer（相机），总线已开，数值在
  DT/lahaina-pmic-overlay.dtsi:62-194，下阶段。
- pm8350b rpmh regulator（仅 ldo1 1.2V）：上游无板级示例、pmic-id 无证据；
  pmr735b 原厂无 regulator 条目。两者 dtsi 已 include。
- remoteproc（adsp/cdsp/slpi/mpss）firmware-name：odin 固件文件名无证据，
  节点保持 disabled（#24/#25 中难度）。
- 触控/指纹/相机/WLAN/蓝牙/NFC 节点/AW8697/UWB/声卡/充电
  pmic-glink：高/极高或中难度，按证据表后续阶段。

## 3. config fragment 追加（2026-12-26）

Image-only fastboot boot 测试无模块打包，新节点驱动改内建：
I2C_QCOM_GENI、SCSI_UFS_QCOM、PHY_QCOM_QMP_UFS、PHY_QCOM_USB_HS、
LEDS_QCOM_FLASH、RTC_DRV_PM8XXX、POWER_RESET_QCOM_PON、
QCOM_SPMI_TEMP_ALARM、QCOM_SPMI_ADC5、SND_SOC + SND_SOC_CS35L41_I2C
（defconfig 原未开 cs35l41）。LTO_NONE 保持（与阶段 3 可比）；
Full LTO 见 §4。

## 4. 编译验证（CNB 64 核容器，-j20 配额）

工具链：容器 apt clang/lld 19.1.7（≥ 内核要求 17.0.1），-j20。

LTO_NONE（与阶段 3 可比）：
- dtb `sm8350-xiaomi-odin.dtb` 82,944 B（骨架 69,737 B，+13,207 B），
  SHA256 `ebad4717c3e898252ee3ba45a0d44ca83faf7d94a2d21944538e7a84b6f7d1ec`；
  dtc 无警告；反编译核对 model/compatible/ramoops/maximum-speed/
  led-sources 等关键节点在位。
- Image 42,052,096 B（阶段 3 为 41,785,856 B；差含 fragment 新增内建
  驱动 + 工具链 clang 19 vs 本地 23），SHA256
  `a5134b38eb90ea3f68963861fdc28894de3d3a061cd5156d9482d7908019bc59`；
  版本串 `7.3.10-KMnO4-odin-dirty`；.config =y 3316 / =m 1534；
  Image 编译耗时 2m35s（-j20）。
- 插曲：首版 DTS 漏 `/dts-v1/;` 致 dtb 语法错误，Image 不受影响；
  修正后 dtb 单独重编通过，补丁 0004 已含修正。
- 产物+日志+config 已回收 `~/workspace/cnb-artifacts/2026-12-26/kmno4-7.3-dts/`
  并本地复核 sha256 与 CNB 一致；checksums/stage07.sha256。
  产物命名含 UNTESTED，禁止 flash。

Full LTO（同 fragment 仅 LTO_NONE→LTO_CLANG_FULL，config diff 已核对
只有 LTO 三行）：
- Image 50,334,208 B，SHA256
  `342f5d3faf6147fe62a0addec86570db8b63ce6d91fe57bb84e093ed9a318f69`；
  编译耗时 10m9s（-j20，链接阶段占大头）；dtb 与 LTO_NONE 版
  逐字节一致（同哈希）。Full LTO Image 反而比 LTO_NONE 大约
  8.3 MB（defconfig 无体积优化、内联膨胀），如实记录，未深究。
- 同目录回收 `Image-7.3.10-KMnO4-odin-full-lto-UNTESTED` + 日志 +
  config，本地 sha256 与 CNB 一致。同样未验证启动、禁止 flash。

## 5. 未验证项

- 全部节点未实机验证：PMIC 供电数值虽取原厂，但 parent supply 路由仿
  sagami、vph 为模板值；UFS/USB/GPU/cs35l41/flash 均只到 DT 编译 +
  Image 编译层级。
- dtb 能否被 ABL 接受、与 vendor_boot/dtbo 的组合行为未测；
  本 dtb 是单板 DTB，不复现原厂多 base + overlay 选板。
- 下一步候选：PM8008 节点、panel k8 驱动 + mdss/dsi enable、
  pmic-glink/battmgr、remoteproc 固件名取证（从固件包清单）。
