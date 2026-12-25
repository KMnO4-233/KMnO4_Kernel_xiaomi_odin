# 阶段 8 实施：PM8008（方案 B）/ k8 panel+mdss / pmic-glink 编译验证

日期：2026-12-26。基线：本地 HEAD `7b9252a`（证据设计
`docs/stage08-pm8008-panel-pmicglink-evidence.md`），上游 Linux
v7.3.10 `ea5adf2e9e933a41805de530979d773340ee0cc0`，叠加
patches/0001+0004+新增 `patches/0005-stage08-pm8008-panel-pmicglink.patch`
（821 行，5 文件）。用户 2026-12-26 02:14 CST 明确确认运行
7.3.10 构建系统编译本补丁。

边界：**全部已编译未验证实机，禁止 flash**；未接触实机。
CNB SSH 入口不在本地记忆/cnb-plan 文件中（仅父对话持有），
故按任务兜底走本地编译：独立 worktree
`build/stage08-panel-src` + 独立输出 `build/linux-7.3.10-odin-stage08`
（与并行 stage08-B vendor_boot 任务的源码树/输出目录隔离，
其未提交改动未覆盖；fragment 在其 stage08-B 段之后追加）。
工具链本地 clang 23（build/host-tools 隔离工具），LTO_NONE，
-j2（与并行构建共存）。

## 1. PM8008（方案 B optional-irq）

- DTS：i2c13 上两颗 `qcom,pm8008` @0x8/@0xc（驱动以 dummy
  占 addr+1），供电 S12B→pm8350_s12、S1C→pm8350c_s1、
  BOB→vreg_bob，14 路 LDO 电压逐值取原厂
  lahaina-pmic-overlay.dtsi:62-194（脚本解析核对）；
  vendor 属性 min-dropout/hpm-min-load 丢弃并注释。
- reset-gpios = tlmm gpio33/35 GPIO_ACTIVE_LOW（原厂 chip-en
  output-high；「enable=reset 反相」为推断，DTS 已标注）。
  gpio35 与 cs35l41 spksw 同号，spksw stage07 已丢弃无冲突，
  声卡阶段恢复时须复核。
- 驱动补丁 `drivers/mfd/qcom-pm8008.c` +20 行：client->irq<=0
  时跳过 irq chip，仅注册 pm8008-regulator 子设备
  （temp-alarm 需 IRQ 资源、gpio 需 irq domain，一并跳过），
  dev_warn 明示。**偏离上游 binding**（interrupts required），
  补丁头与 DTS 注释均声明；原厂无 irq 证据，不臆造。
- config：MFD_QCOM_PM8008=y、REGULATOR_QCOM_PM8008=y（实测
  .config 未降级）。无相机 consumer，regulator 独立 probe。

## 2. k8 panel + mdss

- 新驱动 `drivers/gpu/drm/panel/panel-xiaomi-k8-42-02-0a.c`
  460 行（compatible `xiaomi,k8-42-02-0a` 项目本地、未注册
  上游）+ Kconfig `DRM_PANEL_XIAOMI_K8_42_02_0A` + Makefile。
- 三档 mode 1080×2400：60Hz vbp/vfp/vpw 2000/2704/2、
  90Hz 1000/1336/2、120Hz 500/652/2，hfp/hbp/hpw 40/20/10，
  物理 69.5×154.5mm（mode 里取整 70×155），像素时钟
  490314/490383/490452 kHz（由 porch 推算）。
- DSC 1.1：slice 1080×12、slice_count 1、bpc 10、bpp 8、
  block-prediction；enable() 发 PPS + sleep-out(80ms) +
  display-on（原厂 on 表尾两条移至 enable，仿上游 DSC
  cmd-mode panel 流程）。
- 命令表机械翻译原厂 vendor 格式（dtype/last/vc/ack/
  wait_le16/len/payload；0x39→generic write、0x05→DCS、
  wait→msleep）：on 100 条（原 102 减尾 2）、pre-off 2 条、
  off 2 条（28/10+100ms）。三档 on 表仅 bf/2f 两字节不同
  （60:02/01、90:05/02、120:03/03，脚本逐条比对）；
  drm_panel 无 mode-set 钩子，prepare() 固定 60Hz 速率字节，
  **90/120 动态切换未接线**（timing-switch 表数值记录于
  驱动头注释），选 90/120 mode 只改 host timing。
- 背光 DCS 0x51 12-bit 大端（brightness_large），0–4095、
  init 100、非反相；原厂 inverted-dbv 标志与 mi HBM 实证值
  （51 0F FF=4095）矛盾，按非反相实现并标注未验证。
  原厂 bl-min=2 未在 backlight 框架表达（min 恒 0）。
- reset 序列 <0 10>,<1 10>,<0 1>,<1 10> 照原厂；供电
  vddio=display_prim_vddi(gpio42)/vddd=display_prim_vddd
  (gpio83)/avdd=pm8350c_l13(3.0V)，post-on/pre-off 2ms；
  TE gpio82、reset gpio24 入 DTS（TE 上游 msm host 不消费，
  仅记录）。
- DTS 启用 mdss/mdss_dsi0/mdss_dsi0_phy + panel@0，
  data-lanes <0 1 2 3>。**模板值标注**：vdda=pm8350_l6
  (1.2V)、vdds=pm8350_l5(0.88V) 仿 sm8350-hdk 同硅示例，
  非 odin 实测证据。default-panel/sim 选板逻辑不复现。
- HBM/AOD/FOD/demura/local-HBM 无上游对应，丢弃。
- config：DRM=y、DRM_MSM=y（原 =m）、BACKLIGHT_CLASS_DEVICE=y、
  panel=y；QCOM_OCMEM=y 为 cap 修复（=m 时 DRM_MSM 被降 =m，
  实测）。GPU zap 固件未决，adreno probe 预计失败，DPU/DSI
  路径独立——此判断未验证。

## 3. pmic-glink

- DTS：`&soc` 下 `qcom,sm8350-pmic-glink`+`qcom,pmic-glink`
  节点，无 connector 子节点（orientation/Type-C 图关系无
  odin 证据）；原厂 battery-charger/ucsi/altmode 子节点不照抄
  （上游为 auxiliary 设备，ADSP 服务注册后拉起）。
- config：TYPEC=y（stage08-B 原注 =m 无 connector；pmic-glink
  依赖链要求 =y，否则被 cap）、TYPEC_UCSI=y（cap 修复，
  否则 UCSI_PMIC_GLINK 降 =m，实测）、QCOM_PMIC_GLINK=y、
  BATTERY_QCOM_BATTMGR=y、UCSI_PMIC_GLINK=y；RPMSG 本已 =y。
- **ADSP 固件名无证据、不臆造**：adsp remoteproc 节点保持
  disabled，本节点只会等待 charger_pd 服务，不产生电量
  上报，不声称充电可用。固件名取证仍是下一步共同前置。

## 4. 编译验证（本地，LTO_NONE）

- .config：=y 3432 / =m 1465；本阶段 11 个符号全部 =y
  未降级（MFD/REGULATOR PM8008、DRM、DRM_MSM、panel、
  BACKLIGHT、TYPEC、TYPEC_UCSI、PMIC_GLINK、BATTMGR、
  UCSI_PMIC_GLINK，另 QCOM_OCMEM=y）。
- dtb `sm8350-xiaomi-odin.dtb` 84,880 B（stage07 82,944 B，
  +1,936 B），SHA256
  `f2d35190661a99e33ebc25c5b861691dd970b143e3e8971ca52ae6aeca28dd71`；
  dtc 无警告；反编译核对 pm8008×2/panel/pmic-glink 节点在位。
- Image：46,131,712 B，SHA256
  `467e5f9bf8d651131c69e923f0af85375d4bb69e8784ca72f5a3076c2a2992aa`，
  `Linux version 7.3.10-KMnO4-odin+`，clang/LLD 23.1.8，
  LTO_NONE。首跑被 restart drain SIGTERM 中断（DRM 编译中）；
  增量续跑 30m36s 后链接失败：`xz_dec_microlzma_*` 未定义——
  stage08-B fragment 开 EROFS 后 `lib/xz/xz_dec_lzma2.o` 为旧
  config 下的陈旧对象（无 microlzma 符号，nm 实测），删
  `lib/xz/*.o` 重编后符号齐全，再增量 15m41s 链接成功
  （MAKE_EXIT=0；与并行 stage08-B -j4 构建共存 -j2，墙钟
  被负载拉长）。并行 stage08-B 线同 fragment 预计同坑。
- patch 0005 已在 0001+0004 状态的临时树上 git apply 验证，
  应用结果与 worktree 逐字节一致。

## 5. 产物

本地回收（CNB 入口不在本地文件，未用 CNB；预编译不入 git）：

- `~/workspace/cnb-artifacts/2026-12-26/stage08-panel/`
  `Image-7.3.10-KMnO4-odin-stage08-panel-lto-none-UNTESTED`
  46,131,712 B（哈希见 §4）、
  `sm8350-xiaomi-odin-stage08-panel.dtb` 84,880 B、
  `config-7.3.10-odin-stage08-panel-lto-none`、
  `build73-stage08-panel-local.log`、`SHA256SUMS`。
- 哈希另入 `checksums/stage08.sha256`（panel 段，追加于
  stage08A vendor_boot 段之后，未覆盖）。

## 6. 未验证项

- 全部未实机验证、禁止 flash：PM8008 regulator 能否 probe
  （chip-en 语义、i2c 时序）、panel 点亮/DSC PPS/背光方向、
  mdss vdda/vdds 模板 rail、DRM_MSM=y 后 GPU zap 缺失的
  实际行为、pmic-glink 等待服务行为。
- 90/120Hz 仅 mode 存在，面板速率字节固定 60Hz。
- DTB 被 ABL 接受与否、与 vendor_boot/dtbo 组合未测
  （stage08-B 线在推进）。
