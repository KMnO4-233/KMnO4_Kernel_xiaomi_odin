# 阶段 4：保底轨可打包里程碑 + 研究轨证据表

日期：2026-12-23。负责人：Muse。
边界：不刷机、未接触实机、不运行固件内脚本/二进制；产物只做结构
检查，**不声称可刷/可启动**。用户要求打包第一版 img 做实机测试，
顺序先 5.4 后 7.3.10，指南见 docs/flashing-guide-v1.md。

## 1. 5.4 QGKI modules 编译与对照

命令：沿用阶段 3 工具链（AOSP clang-r416183）与 QGKI .config，
在已有 Image 构建输出上增量 `make … modules`，7m41s，EXIT:0，
日志 logs/stage04-modules-build.log。产出 **99 个 .ko**
（.config =m 63 项，多出的是 techpack 等一配置多模块）。
对照脚本 scripts/compare_modules.py，完整对照
logs/stage04-modules-compare.log。

对照结果（原厂 vendor_boot vendor ramdisk 实测）：
- 原厂共 46 个 .ko：`lib/modules/5.4-gki/modules.load` **45 个**
  一阶段模块（阶段 2 文档记为 40，实测更正为 45）+
  `lib/modules/modules.load` 的 msm_drm.ko 1 个。
- **45 个一阶段模块自编译全部缺失，原因是它们在 QGKI 配置中是
  =y 内建而非模块**（实测 CONFIG_PINCTRL_LAHAINA=y、
  CONFIG_MSM_GCC_LAHAINA=y、CONFIG_COMMON_CLK_QCOM=y、
  CONFIG_QCOM_SCM=y、CONFIG_SCSI_UFS_QCOM=y 等），与原厂 QGKI
  内核形态一致：这批模块的 vermagic 是
  `5.4.86-gf9d99a97a122`（无 -qgki），即它们属于 boot-gki
  纯 GKI 内核的模块集；原厂 QGKI boot 与之并存是出厂设计，
  一阶段加载时与 QGKI 内核 vermagic 不匹配、且驱动已内建，
  预期加载失败/跳过（实机行为未验证，刷机测试时留意 dmesg）。
- msm_drm.ko 自编译有：未 strip 46,216,208 B，`llvm-strip
  --strip-debug` 后 4,233,576 B，原厂 4,281,616 B，量级一致
  （差约 48 KB，构建细节差异，未深究）。vermagic 自编译
  `5.4.86-qgki SMP preempt mod_unload modversions aarch64`，
  原厂多 `-gf9d99a97a122` 后缀（LOCALVERSION_AUTO 无 git 描述所致，
  与阶段 3 Image 版本串差异同因）。
- 自编译其余 98 个 .ko 不在 vendor ramdisk 中，属 vendor_dlkm/
  odm 侧二阶段模块（audio/camera/cnss2/触控/指纹等 techpack 与
  vendor 驱动），原厂对应文件在 super 的 vendor 分区内（未解包，
  按边界不做逐项对照）。其中含 boot ramdisk 里那 5 个音频 dlkm
  的同名模块（adsp_loader/apr/q6_notifier/q6_pdr/snd_event，
  自编译未 strip 体积远大于原厂 strip 版，属预期）。

## 2. BakaSU Manual Hook 原型

钩子清单研究：logs/stage04-bakasu-hooks.md（官方 manual-integrate
页面只读抓取 + 锁定 commit `ed005f8d` 的
tools/manual_hook_check.mk 交叉核对，odin 树逐文件 grep 实测）。
结论：必做 7 函数 / 8 调用点 / 4 文件（fs/exec.c、fs/stat.c、
fs/open.c、kernel/reboot.c）；setuid/initrc/input 三个自动钩子
在 5.4 全部可用；禁止旧钩子 odin 树均不存在；
CONFIG_KALLSYMS_ALL=y 已在 QGKI 配置中，SELinux static 导出
不需要改。SUSFS 不纳入（官方 5.10+，5.4 低于下限）。

集成（方案 A，隔离副本，原始 odin 树保持 pristine）：
- `build/odin-5.4-isolated-src/KernelSU/` 为 kernel/bakasu 固定
  commit `ed005f8d` 的完整副本。原克隆为浅克隆，副本已
  `git fetch --unshallow` 补全（避免 Kbuild 构建期隐式联网），
  HEAD 与工作区干净已断言。未运行任何 setup 脚本。
- `drivers/kernelsu -> ../KernelSU/kernel` 相对符号链接；
  drivers/Makefile/Kconfig 两行改动入
  `patches/0002-bakasu-drivers-link.patch`；8 处钩子调用点入
  `patches/0003-bakasu-manual-hooks.patch`（对原始树 diff 生成，
  可逐行审计）。execve 成功路径在 displaced 处理后跳 out_ret，
  post 钩子在 putname 前执行，是唯一控制流改动，已人工复核。
- 配置 `configs/odin-5.4-bakasu.fragment`：KSU=y、
  MANUAL_HOOK=y、三个 AUTO=y 显式写全；合并后 olddefconfig
  校验 Tracepoint/SUSFS 未选（日志 logs/stage04-bakasu-config.log）。
- 编译：首编因 out_ret 标签后直接声明 extern 报错
  （logs/stage04-bakasu-build.log），修复为标签后空语句 +
  extern 上移函数头（补丁已同步），二编 **EXIT:0**（7m32s，
  日志 logs/stage04-bakasu-build2.log，含 ThinLTO/CFI/SCS 未关）。
  Image **38,597,120 B**（无 BakaSU 版 38,466,048 B，+131,072 B），
  SHA256 `2cd76580fa5d9e7be4ff44a741105da19d0ab34bd315e9523515910e532a3136`，
  版本串 `5.4.86-qgki`。无 BakaSU 版 Image 另存
  build/Image-5.4-qgki-nobakasu（哈希同阶段 3）。
- **未实机验证**：BakaSU 运行时行为、管理器 APK 与 Android 11
  兼容性、与现有 root 方案的共存均未验证。

## 3. boot.img 打包（两个版本）

脚本 scripts/pack_bootimg.py：header v3、page 4096、os_version/
cmdline 取自原厂 boot.img、ramdisk 原厂原样复用、零填充至
192 MiB 分区容量（与原厂镜像同大小）。vendor_boot 保持原厂
不重打包：其 vendor ramdisk 模块与 DTB 均与原厂启动链配套，
本阶段只换 boot 内核验证打包管线，改 vendor_boot 只会引入变量
（且一阶段模块与 QGKI 内核的 vermagic 关系是出厂形态，见 §1）。
产物放 `release/`（*.img 已被 .gitignore 排除，不入 git）：

| 文件 | kernel | 大小 | SHA256 |
|---|---|---|---|
| `release/boot-odin-5.4-qgki-bakasu-v1.img` | 38,597,120 B（BakaSU 版） | 201,326,592 B | `c07f833fbb5a2f160e88026f63fd91dda1d2f73ed13c4d80b4fa033b338ba463` |
| `release/boot-odin-7.3.10-experimental-untested-v1.img` | 41,785,856 B（阶段 3 Image） | 201,326,592 B | `a4d24764169130d076bff091129864ae7e0f426eb3be146b6274b392321def6b` |

结构检查（scripts/parse_bootimg.py 回读 + 字节级核对）：
两镜像 header v3/1580、os 11.0.0 patch 2021-10、cmdline 空
（与原厂一致）、kernel 段与对应 Image 逐字节一致、ramdisk 段
与原厂逐字节一致（SHA256
`85edb62cca035b36b1dc0cb65ae31f4abec821148e9813c69532873e3e803c5f`，
898 cpio 条目）、内容末尾分别为 58,802,176 / 61,988,864 B，
均远小于 192 MiB 分区。日志 logs/stage04-parse-*.log。
哈希汇总 checksums/stage04.sha256（103 行，含 99 个 .ko）。

7.3.10 实验版预期（明示）：vendor 模块与 7.3 不兼容、DTS 仅
骨架无外设驱动，大概率无法进入 Android；价值在验证启动链/
pstore。文件名已标注 experimental-untested，指南要求只
`fastboot boot` 临时启动、禁止 flash。

实机回传核对（用户 root 终端，2026-12-23）：当前槽位 _a；
dtbo_idx=39（odin overlay，与阶段 2 解析一致）；dtb_idx=0
对应 dtb 拼接第 0 个 base「Lahaina V2.1 SoC」
（qcom,msm-id revision 0x20001，GPU pwrlevel bin0 顶档
840 MHz、bin1/2 顶档 900 MHz），888 Plus 选板正确；
cpu7 最高频 2,995,200 kHz，3.0 GHz 实机确认；面板
k8_42_02_0a_dsc；verifiedbootstate=orange、vbmeta unlocked。
pstore 为空且 dmesg 无 ramoops 字样的分析见
docs/flashing-guide-v1.md §5（原厂代码注册应有
msm_reserve_ramoops_memory 等打印，可能为日志覆盖/记录已被
消费/注册失败，待只读核查区分）。

## 4. 研究轨：odin DTS 外设证据表

docs/odin-peripheral-evidence.md：35 项外设逐项实测 grep 核对
（原厂 DT / 5.4 树 / 上游 7.3.10 树），难度计数
**低 12 / 中 9 / 高 8 / 极高 6**。上游已有可直接用的：
显示 DPU/DSI、GPU freedreno A660、cs35l41、USB、UFS、
cpufreq-hw、iris、PCIe、GENI QUP、SoC 基础设施、按键/霍尔、
闪光 LED。极高（闭源依赖）：相机整栈、WLAN QCA6490、指纹、
传感器 SSC、无线充/2S、安全子系统。
纠正旧记录：上游 7.3.10 sm8350 支持比阶段 1 记录完整
（IPA/iris/remoteproc/PMIC dtsi/pmic_glink 等均已有，
camera 仍无、audio 缺 bolero/machine、ath11k 不支持 QCA6490）；
wil6210 合并 DT 自相矛盾实装未证实；原厂 USB 只启用 HS。
本阶段未改 DTS 骨架（证据表 §5 指出 PMIC population 已证实，
骨架可据此补 include，留待阶段 5）。

## 5. 未验证项

两镜像均未验证启动；BakaSU 运行时/管理器未验证；一阶段模块
在 QGKI 内核下的实际加载行为未验证；pstore 实机状态未定论；
AVB 在解锁状态下对自制 boot 的实际校验行为未验证
（verifiedbootstate=orange 为实机回传，仍以实测为准）。
