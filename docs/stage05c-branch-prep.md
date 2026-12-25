# 阶段 5c：v2 后继分支预制（clang11+BakaSU 镜像 / 管理器 APK / INIT_STACK 分析）

日期：2026-12-24。边界：全部本机编译/打包/下载，未刷机、未接触
实机；新镜像**未验证启动**，实机只许 `fastboot boot` 临时启动，
**禁止 flash**。背景见 docs/stage05-diagnosis.md 与
docs/stage05b-branch-prep.md：v2 三个 trimmed 镜像待测，顺序
CONTROL → 5.4 nobakasu clang12 → 5.4 bakasu clang12（今天顺序
不变，flashing-guide 未改）；stage05b 已预制 CONTROL footer 两版
与 nobakasu clang11 trimmed。本阶段补齐判定表里剩余两个后继
分支 + 管理器：

- 分支 A（nobakasu clang12 黑、nobakasu clang11 通）：立刻需要
  bakasu clang11 版——已编译打包（§1）。
- 任一 bakasu 版启动成功：验证 BakaSU 需要管理器——已溯源并
  下载官方 release APK（§2）。
- 分支 B（nobakasu clang11 也黑）：下一步变量是配置差异
  （INIT_STACK 等）——只分析、备 fragment，未编译（§3）。

哈希 checksums/stage05c.sha256；日志
logs/stage05c-build-clang11-bakasu.log、
logs/stage05c-verify-clang11-bakasu.log。

## 1. clang11 + BakaSU trimmed 镜像

源码 build/odin-5.4-isolated-src（阶段 4 BakaSU 手动钩子集成：
fs/exec.c、fs/stat.c、fs/open.c、kernel/reboot.c 钩子，
drivers/kernelsu → ../KernelSU/kernel）；工具链原厂
build/toolchains/clang-r383902b1（clang 11.0.2 build 6877366，
来源见 stage05b §2.1）；config 以阶段 4 bakasu .config
（build/odin-5.4-qgki/.config）为起点 olddefconfig，输出
build/odin-5.4-qgki-clang11-bakasu，不覆盖现有产物。
脚本 scripts/build-5.4-odin-clang11-bakasu.sh 内置守卫并已实测
通过：四钩子文件 ksu_handle 存在、drivers/kernelsu 符号链接
存在、工具链版本串逐字为
`Android (6877366 based on r383902b1) clang version 11.0.2`、
olddefconfig 前后 CONFIG_KSU=y 且
LTO_CLANG/CFI_CLANG/SHADOW_CALL_STACK 全保留（未关安全机制）。

编译成功（MAKE_EXIT:0，3027 个 CC；中途本机 runtime 重启在
ThinLTO 链接阶段中断一次，增量续编完成，日志含两次运行）。
构建日志实测 BakaSU version code 35350、version name
v1.0.0-ed005f8d，与阶段 4 clang12 版一致。

- Image：build/Image-5.4-qgki-bakasu-clang11，38,728,192 B，
  SHA256 a84f9300cd40148a9d829a027429a7ba4b877bee1cbbb906a154a284d03104fb
  （nobakasu clang11 38,531,584 B，差 196,608 B 即 BakaSU 本体；
  clang12 bakasu 38,597,120 B）。
- 版本串：`Linux version 5.4.86-qgki (root@htch-runtime)
  (Android (6877366 based on r383902b1) clang version 11.0.2
  (…b397f81060ce…), LLD 11.0.2 …) #2 SMP PREEMPT`，
  编译器串与原厂一致；Image 内 ksu_handle 字符串 5 处命中。
- arm64 header：text_offset=0x80000、flags=0xa、magic ARM\x64、
  image_size=42,237,952，与原厂/nobakasu clang11 同构。
- .config 纯度（diff 实测）：对 clang12 bakasu 版仅三项
  （CC_VERSION_TEXT、CLANG_VERSION=110002、clang12 独有
  CC_HAS_ASM_INLINE=y）；对 nobakasu clang11 版仅多 KSU 配置块。
  即工具链与 BakaSU 各为单一变量。RELR=y、INIT_STACK_NONE=y
  仍在（§3 的下一变量）。

打包 trimmed 无 footer（scripts/pack_bootimg.py --pad-to 0，
原厂 ramdisk），与 v2/v2b trimmed 同构：

| 文件 | 大小 | SHA256 |
|---|---|---|
| release/boot-odin-5.4-qgki-bakasu-clang11-trimmed-v2c-untested.img | 58,933,248 | 9bccf2499150400d07b00751a1e20e3c586daeb5420e174461b87cf3f90ce61c |

结构校验（scripts/compare_bootimg.py，日志
logs/stage05c-verify-clang11-bakasu.log）：header v3/1580、
os_version=0x1600015a、cmdline 空、reserved 全 0、
kernel_size=38,728,192（段 SHA256 与 Image 一致）、ramdisk 与
原厂逐字节一致（85edb62c…）、对齐填充全零、无 AVB footer、
内容尾即文件尾；与 nobakasu clang11 trimmed（58,736,640 B）
大小差 196,608 B，恰为 kernel 大小差。未验证启动，禁止 flash。

## 2. BakaSU 管理器 APK 溯源（已下载官方 release asset）

本地 kernel/bakasu 锁定 commit ed005f8d（2026-12-22，origin
github.com/Baka-SU/BakaSU）。内核侧版本：kernel/Kbuild 公式
`KSU_VERSION = 30000 + commit_count + 700`，阶段 4 与本阶段
构建日志实测 version code **35350**、version name
`v1.0.0-ed005f8d`（本地浅克隆无 tag，TAG_NAME 回退 v1.0.0）；
UAPI 版本 `KERNEL_SU_UAPI_VERSION = 7`（uapi/supercall.h）。

官方仓库 release 核查（2026-12-24 查
https://github.com/Baka-SU/BakaSU/releases/latest）：最新且为首个
release 是 **v1.0.0**（release 说明自述 "publishing our first
release"），其 changelog 最高 PR 号 #714，不含 ed005f8d 的
#718，即 v1.0.0 tag 在锁定 commit 之前；**不存在与 ed005f8d
精确对应的官方 release**。v1.0.0 的 arm64 管理器 asset 为
`BakaSU_v1.0.0_35341-arm64-v8a-release.apk`（文件名格式与
manager/build.gradle.kts 的
`BakaSU_${versionName}_${versionCode}-arm64-v8a-release.apk`
一致，versionCode 同为 30000+commit_count+700 公式，即 tag 处
commit_count 比 ed005f8d 少 9）。

兼容性依据（源码实测，非推测）：

- 管理器与内核的完整功能判定是 UAPI 版本相等
  （manager/common Natives.isFullFeatured()：
  kernelUAPIVersion == managerUAPIVersion），UAPI 版本自
  34966 引入、当前为 7，35341 与 35350 同在 UAPI 7 区间
  （本地只能确认 ed005f8d 处为 7，tag 处的值未直接核到，
  属残余不确定性；实机装上后管理器首页会直接显示内核/UAPI
  版本，可当场核对）。
- 管理器侧 MINIMAL_SUPPORTED_KERNEL=35002，内核 35350 高于下限。
- 内核 config CONFIG_KSU_MULTI_MANAGER_SUPPORT=y、
  DISABLE_MANAGER 未开，官方管理器可被识别。

结论：v1.0.0 / 35341 是与锁定 commit 对应关系最清楚的官方
release 管理器（最近的官方 release、落后内核 9 个 commit、
同 UAPI 代际），已从官方 GitHub release 下载到 release/
（不入 git，未用镜像站）：

| 文件 | 大小 | SHA256 | 来源 |
|---|---|---|---|
| release/BakaSU_v1.0.0_35341-arm64-v8a-release.apk | 11,162,056 | 5c6bcda2f965bdefbdbb80ed4e9ebe0999c8619985beef4aee1c37bc4932a8da | https://github.com/Baka-SU/BakaSU/releases/download/v1.0.0/BakaSU_v1.0.0_35341-arm64-v8a-release.apk |

APK 本体核对：包名 com.resukisu.resukisu（与源码
defaultManagerPackageName 一致）、versionName v1.0.0、
含 lib/arm64-v8a/libkernelsu.so。未在实机安装验证；任一
bakasu 版启动成功后装此 APK 验证，首页应显示内核版本
35350 / UAPI 7，若显示不兼容再回溯（届时考虑官方 CI
artifact 或等新 release，不用第三方 APK）。

## 3. INIT_STACK 配置分支分析（只分析，未编译）

分支条件：nobakasu clang11 也黑 → 工具链变量排除，下一个变量是
与原厂的配置差异。原厂 IKCONFIG vs 我们（clang12 bakasu 版）
diff 共 41 项（logs/stage05-ikconfig-diff.log）；换到 nobakasu
clang11 后，工具链三项（CC_VERSION_TEXT/CLANG_VERSION/
CC_HAS_ASM_INLINE）与 KSU 十一项自动消失，剩余 27 项分两类：

### 3.1 开源源码里不存在、不可调（小米闭源特性）

原厂 =y/=m、开源树无此 Kconfig 符号（已逐项 grep 核实）：
MIGT、MIHW、MILLET、MIUI_ZRAM_MEMORY_TRACKING、
MI_MEMORY_SYSFS(m)、MI_RECLAIM、MI_UFS_FFU、OEM_KERNEL、
PACKAGE_RUNTIME_INFO、UFSGKI、UFS_WB、CLD；另原厂 =n 且无符号
的 MIGT_ENERGY_MODEL、FINGERPRINT_GOODIX_TA、SCSI_SKHPB、
TOUCHSCREEN_GOODIX_BRL、TOUCHSCREEN_ST_FTS_V521_DUAL、
TOUCHSCREEN_SYNAPTICS_TCM_S3908P、
TOUCHSCREEN_XIAOMI_TOUCHFEATURE_DUAL（=n 对行为无影响）。
这些无法靠 config 补齐；若黑屏真由闭源特性缺失导致（如某驱动
等待小米框架），config 路线走不通，需转驱动级排查——但先验低：
同基线开源树是小米官方发布的 odin 内核源码，缺闭源特性预期是
功能缺失而非极早期全黑。

### 3.2 开源可调（6 项）

| 符号 | 原厂 | 我们 | 可调性与预期影响 |
|---|---|---|---|
| INIT_STACK_ALL_ZERO / INIT_STACK_NONE | ALL_ZERO=y | NONE=y | choice（security/Kconfig.hardening），依赖 CC_HAS_AUTO_VAR_INIT_ZERO=y（clang11 config 已满足）。全栈零初始化改变所有函数栈帧内容与代码生成，能掩盖/暴露未初始化变量类问题；若某早期驱动对栈内容敏感，症状可能翻转。单变量首选 |
| RELR / TOOLS_SUPPORT_RELR | 无此符号 | =y | arch/Kconfig，default y。RELR 改变内核动态重定位打包格式（.relr.dyn）；若 ABL/早期重定位代码不处理 RELR 段，极早期挂死与此相容。强候选单变量之二 |
| DEBUG_POWER_MI | =y | =n | drivers/pinctrl/qcom/Kconfig，bool default n。QGKI 电源调试配置，影响面小 |
| REGION_IS_CN | =y | =n | lib/Kconfig，bool default n。区域标志，个别驱动分支 |
| ZRAM_WRITEBACK | =y | =n | drivers/block/zram/Kconfig，依赖 ZRAM=y（已满足）。zram 回写，启动早期无关 |

### 3.3 建议顺序（每步单变量、trimmed 无 footer、fastboot boot）

1. **INIT_STACK_ALL_ZERO 单变量**：fragment 已存
   configs/odin-5.4-init-stack-all-zero.fragment（仅
   `CONFIG_INIT_STACK_ALL_ZERO=y`），合并到 nobakasu clang11
   .config 后 olddefconfig，断言 ALL_ZERO=y/NONE 未选。
   预期 Image 变大（每函数加清零），其余不变；通→坐实栈
   初始化变量，随后 bakasu 版同 fragment 重编；黑→下一步。
2. **RELR 关闭单变量**（clang11 nobakasu 基线，
   `CONFIG_RELR=n`，不叠加 INIT_STACK）：通→重定位格式变量。
3. **最小组合**：INIT_STACK_ALL_ZERO + RELR=n +
   DEBUG_POWER_MI=y + REGION_IS_CN=y + ZRAM_WRITEBACK=y
   （可调项全对齐原厂）：通→组合内二分；黑→配置差异基本
   排除，转闭源特性/驱动级排查（ABL 日志途径、逐驱动裁剪）
   或回头怀疑 fastboot boot 方式本身。

本节仅分析，**未编译**上述任一版；触发条件（nobakasu clang11
黑）未发生前不预制，避免无谓占用与混淆对照组。

## 4. 分支判定表（接续 stage05b §3）

全部 fastboot boot 临时启动，禁止 flash；今天的测试顺序不变
（CONTROL trimmed → nobakasu clang12 trimmed → bakasu clang12
trimmed）。stage05b 表格未变部分不重复，仅列新增/更新行：

| 结果 | 判定 | 下一步测 |
|---|---|---|
| CONTROL 通，nobakasu clang12 黑，nobakasu clang11（v2b）通 | 工具链变量坐实 | **bakasu clang11 trimmed（本预制 v2c）**：通→5.4+BakaSU 管线全通，装管理器 APK（§2）验证 35350/UAPI 7，进 flash 决策（备份确认后）；黑→BakaSU 钩子在 clang11 下的问题，查钩子 |
| CONTROL 通，nobakasu clang12 黑，nobakasu clang11（v2b）黑 | 工具链排除，配置差异/闭源特性 | 按 §3.3 编 INIT_STACK_ALL_ZERO 单变量版（fragment 已备）；再 RELR=n；再最小组合 |
| 任一 bakasu 版通（clang12 v2 或 clang11 v2c） | BakaSU 内核侧通 | 装 release/BakaSU_v1.0.0_35341-arm64-v8a-release.apk，核对首页内核 35350/UAPI 7 与 root 授权 |
| CONTROL 通，nobakasu 通，bakasu clang12 黑 | BakaSU 钩子（stage05b 原行） | 本预制 v2c 可作交叉对照（同钩子不同工具链）：v2c 通→钩子×工具链交互；v2c 黑→钩子本身 |
| CONTROL 黑 | 管线/footer（stage05b 原行） | CONTROL footer 两版（v2b），本预制不参与 |

未验证项：v2c 镜像未验证启动；管理器 APK 未实机安装、tag 处
UAPI 值未直接核到；INIT_STACK/RELR 两版未编译（按设计）。
