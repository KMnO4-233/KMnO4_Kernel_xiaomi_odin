# 阶段 8（进行中）：7.3 PM8008 / k8 panel+mdss / pmic-glink 证据核查

日期：2026-12-26。基线 commit `7694d01`（stage07）。
边界：只读核查原厂 DT（DT/ = kernel_devicetree odin-r-oss）与上游
7.3.10 树文本；未刷机、未接触实机。**本阶段尚无新编译产物；
一切后续产物均未验证启动、禁止 flash。**

> 执行风险提示：本轮对上游树目录清单的工具结果触发了执行风险检查。
> 按系统要求，在用户明确确认「可以运行/编译这棵上游树内容（本地或
> CNB）」之前，不执行其构建系统、不 apply 补丁到该树、不运行其中
> 脚本。因此本文件只落证据结论与可直接实施的设计；DTS/驱动扩充
> 与编译验证待确认后继续（CNB 主机已探活：64 核 / 128 GiB 在线）。

## 1. PM8008（证据 #21，中难度）

### 1.1 原厂证据（完整）

- `DT/lahaina-pmic-overlay.dtsi:62-194`，挂 `&qupv3_se13_i2c`
  （= 上游 i2c13，stage07 已开总线）：
  - `pm8008i@8` + `pm8008i@9`：chip/revid 在 @8，regulator 在 @9；
  - `pm8008j@c` + `pm8008j@d`：同理 @c/@d。
  即两颗 PM8008，每颗占两个 I2C 地址（与上游驱动
    `devm_i2c_new_dummy_device(addr + 1)` 的双地址模型一致）。
- 供电（原厂 label → stage07 上游 label）：
  `S12B`→`pm8350_s12`、`S1C`→`pm8350c_s1`、`BOB`→`vreg_bob`
  （DT/lahaina-regulators.dtsi:150/349/783 核对）。
  - i：vdd_l1_l2=S12B、vdd_l3_l4=BOB、vdd_l5=S1C、vdd_l6=BOB、vdd_l7=BOB
  - j：vdd_l1_l2=S12B、vdd_l3_l4=S1C、vdd_l5=BOB、vdd_l6=BOB、vdd_l7=BOB
- 14 路 LDO 电压范围全部有原厂数值（i: L1 1.000–1.104V、
  L2 0.944–1.152、L3 2.696–3.000、L4 2.696–2.904、L5 1.696–1.800、
  L6 2.696–2.904、L7 2.696–3.000；j: L1 0.944–1.152、L2 0.944–1.056、
  L3/L4 1.728–1.800、L5 2.696–2.904、L6 2.800 固定、L7 2.808–3.600）。
  `qcom,min-dropout-voltage` / `qcom,hpm-min-load` 为 vendor 属性，
  上游 binding 无对应，丢弃并记录。
- 使能脚：`pm8008i_active` = tlmm gpio33、output-high、drive 2；
  `pm8008j_active` = tlmm gpio35、output-high、drive 2
  （DT/lahaina-pinctrl.dtsi:2879-2905）。注意 gpio35 与 cs35l41
  spksw 同号（stage07 已丢弃 spksw 属性，未占用），无冲突；
  但声卡阶段若恢复 spksw 须复核此复用。
- 原厂无 interrupt 属性、无 irq gpio（odin/common/pinctrl 全文
  grep gpio33/gpio35 仅上述使能态）。

### 1.2 上游缺口（关键）

- 上游 binding `qcom,pm8008.yaml`：compatible `qcom,pm8008`
  （单节点 @8 / @c，regulator 子节点 ldo1–7），**interrupts 为
  required**；reset-gpios 可选。
- 上游驱动 `drivers/mfd/qcom-pm8008.c` probe 无条件
  `devm_regmap_add_irq_chip_fwnode(..., client->irq, ...)`，
  无 irq 时 probe 失败；子设备含 pm8008-regulator /
  qpnp-temp-alarm（带 IRQ 资源）/ pm8008-gpio。
- reset 语义：驱动 `devm_gpiod_get_optional("reset", GPIOD_OUT_LOW)`，
  配 `GPIO_ACTIVE_LOW` 时物理输出高 = 解除复位，与原厂
  gpio33/35 output-high 的电平一致；但原厂称其为 chip-en
  （`qcom,pm8008-chip-en` regulator），「enable = reset 反相」
  是推断、非原厂明示，须标注。

### 1.3 结论与待实施设计

证据足够写全两颗节点（地址/供电/电压/使能脚），但**缺 irq 证据**，
二选一，待确认后实施并编译验证：

- 方案 A（保守）：节点完整写入但 `status = "disabled"`，注释 irq
  缺口；dtb 可编译、无运行时收益，相机阶段再启用。
- 方案 B（驱动适配）：给上游 pm8008 驱动加 optional-irq 路径
  （client->irq <= 0 时跳过 irq chip，temp-alarm/gpio 子设备
  降级或跳过），节点启用、reset-gpios = gpio33/35 ACTIVE_LOW。
  收益是 regulator 真正 probe；风险是与上游 binding required
  interrupts 不符（本地补丁，须在补丁说明中声明偏离）。

倾向 B 的最小版（仅 regulator 需要，相机供电），但须编译验证
且未验证启动。config 需追加：`MFD_QCOM_PM8008=y`、
`REGULATOR_QCOM_PM8008=y`（Kconfig 符号已核）。

## 2. k8 panel + mdss（证据 #4 中 / #5 低）

### 2.1 原厂证据（命令序列完整）

- 面板文件 `DT/display/dsi-panel-k8-42-02-0a-dsc-cmd.dtsi`
  （1883 行）：cmd mode、4 lane、burst、TE pin、reset 序列
  `<0 10>,<1 10>,<0 1>,<1 10>`、物理尺寸 69.5×154.5 mm。
- 三档 timing 均为 1080×2400、DSC 1.1（slice 1080×12、bpc 10、
  bpp 8、block-prediction）、panel clockrate 1.1 GHz：
  - 60 Hz：hfp/hbp/hpw 40/20/10，vbp/vfp/vpw 2000/2704/2
  - 90 Hz：40/20/10，1000/1336/2
  - 120 Hz：40/20/10，500/652/2
  每档有完整 on / pre-off / off / timing-switch 命令序列
  （vendor 格式：dtype,last,vc,ack,wait,len,payload…），
  可机械翻译为上游 panel 驱动的 DCS 命令表；mi,* 后半
  （HBM/AOD/FOD/demura/local-HBM）上游无对应，首版丢弃并记录。
- 背光：DCS 控制，`bl-min 2 / bl-max 4095`、init 100
  （common:279-289）；mi hbm 命令 `51 0F FF`（=4095）、
  `51 07 FF`（=2047）实证 0x51 为 12-bit 大端亮度。
  `qcom,mdss-dsi-bl-inverted-dbv` 标志与上述数值方向矛盾，
  首版按非反相实现并标注未验证。
- 供电 entries（lahaina-sde-display-common.dtsi:230-266）：
  vddio 1.8V、vddd 1.8V、avdd 3.0V，各 post-on/pre-off 2 ms；
  板级实际路由：`&sde_dsi` vddio=`display_prim_vddi`(gpio42)、
  vddd=`display_prim_vddd`(gpio83)、avdd=`L13C`（odin:410-415；
  L13C = pm8350c_l13，stage07 已定义 3.0V，一致）。
  TE gpio82、reset gpio24（common k8 覆盖）。
- default-panel 指向 sim 节点、靠 bootloader 探测的疑点不变
  （证据 #4）；上游单板 DTS 直接挂 k8，不复现选板逻辑。

### 2.2 上游现状

- sm8350.dtsi：`mdss`（qcom,sm8350-mdss，disabled）、
  `mdss_mdp`（qcom,sm8350-dpu）、`mdss_dsi0`（disabled，
  refgen-supply 已备）、`mdss_dsi0_phy`（disabled）。
  HDK 示例：`&mdss_dsi0 { vdda-supply; status okay }`、
  `&mdss_dsi0_phy { vdds-supply; status okay }`、`&mdss okay`，
  endpoint data-lanes <0 1 2 3>。odin 的 vdda/vdds 具体 rail
  原厂 DT 未直接给出（vendor 节点命名不同），HDK 用
  l6b/l5b；odin 套用 pm8350_l6/pm8350_l5 属同硅推断，须标注
  为模板值、非 odin 实测。
- 无 k8 panel 驱动；panel 框架 + msm DPU/DSI/DSC 齐全。
  DRM_MSM 现为 =m（stage07 因 GPU zap 固件未决）；
  显示首版若要随 Image 启动，须评估 DRM_MSM 改 =y 的影响
  （与 GPU 共用驱动，zap 缺失时 GPU probe 失败但 DPU/DSI
  路径独立——此判断未验证，须编译+实机前复核）。

### 2.3 待实施设计

新写 `panel-xiaomi-k8-42-02-0a.c`（compatible 项目本地
`xiaomi,k8-42-02-0a`，标注未注册上游）：三档 mode + DSC 参数、
on/off 命令表（自原厂序列翻译，保留 wait）、backlight
0–4095（0x51 12-bit）、reset 序列、TE/reset gpio、vddio/vddd/
avdd 三路 supply；DTS 启用 mdss/mdss_dsi0/phy0 并挂 panel。
工作量主要在命令表翻译与校验，须编译验证；HBM/AOD/FOD、
120 Hz 动态切换语义、inverted-dbv 均列未验证。

## 3. pmic-glink（证据 #7，中难度）

### 3.1 原厂证据

- `DT/lahaina.dtsi:5563-5586`：`qcom,pmic-glink`，channel
  `PMIC_RTR_ADSP_APPS`，protection-domain `tms/servreg` +
  `msm/adsp/charger_pd`；子节点 battery-charger / ucsi-glink /
  altmode-glink。common 给 thermal-mitigation 与
  wireless-fw-name，odin 给 mi,support-wireless/2s（#8 极高，
  不在本阶段范围）。

### 3.2 上游现状

- binding `qcom,pmic-glink.yaml`：仅 compatible 必填，
  `qcom,sm8350-pmic-glink` + `qcom,pmic-glink`（HDK 示例）；
  connector 子节点可选（Type-C 图关系）。odin 的 orientation
  gpio、connector 端点关系无原厂证据（extcon 已单独记录），
  首版可只加无 connector 的节点，UCSI 图关系留缺口。
- 驱动：`QCOM_PMIC_GLINK`（depends RPMSG/TYPEC/DRM/NET）、
  `BATTERY_QCOM_BATTMGR`（含 SM8350 variant 与 fallback）、
  `UCSI_PMIC_GLINK`，符号已核。battmgr/ucsi 为 auxiliary
  设备，由 pmic_glink 核心按 ADSP 服务注册拉起，无需 DT 子节点；
  原厂 battery-charger/ucsi/altmode 子节点不照抄。
- 前置依赖：ADSP remoteproc 必须先启动并注册 charger_pd。
  odin ADSP 固件文件名无证据（stage07 已记录，节点保持
  disabled）；HDK 用 `qcom/sm8350/adsp.mbn`，套用到 odin
  属推断。无固件证据则 pmic-glink 节点加了也只会等待服务，
  不产生电量上报——须如实标注，不声称充电可用。

### 3.3 待实施设计

DTS 加 `pmic-glink` 节点（sm8350 compatible，无 connector、
注释 orientation/connector 缺口与 ADSP 固件前置）；config
追加 QCOM_PMIC_GLINK / BATTERY_QCOM_BATTMGR /
UCSI_PMIC_GLINK =y（依赖链 olddefconfig 时核对）。
ADSP 固件名取证（固件包清单）是解锁本项与音频/传感器的
共同前置，列下一步。

## 4. 本轮结论汇总

| 项 | 证据 | 缺口 | 可否直接实施 |
|---|---|---|---|
| PM8008 | 地址/供电/14 路电压/使能脚完整 | irq 无证据；enable=reset 为推断 | 方案 A/B 二选一（倾向 B 最小版） |
| k8 panel+mdss | 三档 timing/DSC/命令表/供电/TE/reset 完整 | vdda/vdds rail 为同硅推断；inverted-dbv 矛盾；HBM/AOD/FOD 无对应 | 可新写 panel 驱动 + 启用 mdss/dsi0 |
| pmic-glink | 原厂节点/通道/PD 完整；上游 binding/驱动齐 | ADSP 固件名无证据；connector/orientation 无证据 | 可加节点+config，功能待 ADSP |

阻塞：上游树执行风险检查——待用户明确确认可运行/编译该树
（本地或 CNB）后，立即按上述设计实施 DTS/驱动扩充、CNB 编译、
产物回收 `~/workspace/cnb-artifacts/2026-12-26/` 并 sha256、
本地 commit（敏感扫描）。未验证启动、禁止 flash、不刷机、
不推 GitHub 的纪律不变。
