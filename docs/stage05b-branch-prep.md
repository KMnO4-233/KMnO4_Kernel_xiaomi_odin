# 阶段 5b：v2 分支预制（CONTROL footer 对照 + 原厂工具链重编）

日期：2026-12-24。边界：全部本机打包/编译，未刷机、未接触实机；
所有新镜像**未验证启动**，实机只许 `fastboot boot` 临时启动，
**禁止 flash**。背景见 docs/stage05-diagnosis.md：v2 对照组已交付
待测，顺序 CONTROL trimmed → 5.4 nobakasu trimmed → 5.4 bakasu
trimmed；仅 CONTROL 黑时测 AVB footer 版。本阶段把两个分支的
下一步镜像预制好，测完一步不用等：

- 分支 1（CONTROL 黑）：原 v2 只有 bakasu 的 footer 版，footer
  变量与 BakaSU/自编译内核变量耦合；补 CONTROL 的 footer 对照，
  单独隔离 footer。
- 分支 2（CONTROL 通、nobakasu 黑）：判定自编译内核本身，
  下一步换原厂工具链 clang-r383902b1 重编；预制该镜像。

哈希 checksums/stage05b.sha256；校验日志
logs/stage05b-verify-control-footer.log、stage05b-build-clang11.log。

## 1. 任务 A：CONTROL + AVB footer 两个对照镜像

原厂 kernel 段从 vendor/odin-android11/extracted/boot.img 提取
（header v3，kernel_size=47,452,672，段偏移 4096；提取物
build/stock-kernel-extracted-Image，SHA256
ae87fac8ce170ef35817ccd75cf9da0086241d592345eaf5e39eef43d38eef85，
版本串 `5.4.86-qgki-gf9d99a97a122`，编译器串
`Android (6877366 based on r383902b1) clang version 11.0.2`）。
打包脚本 scripts/pack_bootimg.py 本阶段扩展：`--avb-hash-footer`
+ `--pad-to 0` 时 blob+footer 直接附在内容尾（文件尾），
`--pad-to 192MiB` 时保持原行为（footer 在分区尾，与原厂同构）。

| 文件 | 大小 | SHA256 | 结构 |
|---|---|---|---|
| release/boot-odin-CONTROL-stockkernel-repack-trimmed-avbfooter-v2b-untested.img | 67,658,688 | 6a27158abde2bcc88029722cb4dcf9d08006442d6e5c030401fc99973e0b1870 | 内容 67,657,728 + 896 B vbmeta blob + 64 B AVBf（文件尾） |
| release/boot-odin-CONTROL-stockkernel-repack-avbfooter-v2b-untested.img | 201,326,592 | c57f966b1e51ef60981df53b37ae002e5c18b289a8fb6cf77f0bdbd577a4b864 | 内容 + blob + 零填充 + AVBf 在分区尾，与原厂同构 |

校验（scripts/verify_avbfooter.py，新增；逐项实测）：

- header 页 [0:4096) 与原厂逐字节一致（kernel_size=47,452,672、
  ramdisk_size=20,196,053、os_version=0x1600015a、header v3/1580、
  reserved 全 0、cmdline 空）。
- kernel 段与原厂逐字节一致；ramdisk 与原厂逐字节一致
  （SHA256 85edb62cca035b36b1dc0cb65ae31f4abec821148e9813c69532873e3e803c5f）。
- trimmed 版前 67,657,728 B 与原厂 boot.img 前缀逐字节一致
  （即 v2 CONTROL trimmed 本体 + 960 B 尾部）。
- 两版 footer：AVBf v1.0，original_image_size=67,657,728，
  vbmeta_offset=67,657,728，vbmeta_size=896，reserved 全 0；
  192 MiB 版 footer 位于 201,326,528（文件/分区尾），
  blob 与 footer 间 133,667,904 B 全零，与原厂一致。
- vbmeta blob：AVB0，libavb 1.0，auth=0、aux=640、algorithm=0
  (NONE)，单个 sha256 hash descriptor（partition=boot，
  image_size=67,657,728，salt 32 B，digest 32 B，flags=0）；
  digest 已验算 = sha256(salt + image[:67,657,728])，两版均自洽。
- 与现有 bakasu footer 两版同构：同为极简 blob（desc_sz=200），
  footer 处理在各内核间是同一变量水平；verify 脚本对 bakasu
  两版复验亦全部通过（digest 自洽）。

192 MiB 版与原厂 boot.img 的差异（逐字节 diff 实测）：共 330 B
不同，全部落在 vbmeta blob 区间 [67,657,728, 67,658,624) 内；
body、零填充、footer 64 B 均与原厂逐字节一致。blob 内差异点：

1. salt 随机不同 → digest 随之不同（预期，digest 对各自
   salt 自洽已验算）。
2. 原厂 desc_sz=592，含 4 个 property descriptor
   （fingerprint / os_version / security_patch×2）；我们的
   极简 blob desc_sz=200，仅 hash descriptor，aux 其余全零。
3. 原厂 release string 为 `avbtool 1.1.0`，我们为空。

即：192 MiB 版是原厂镜像的近重构，唯一结构差异是极简 vbmeta
blob（无 property/release 串）+ 随机 salt。若此镜像 fastboot
boot 仍黑屏，变量只剩极简 blob 本身 / fastboot boot 方式 /
ABL 行为（见 §3 判定）。

## 2. 任务 B：原厂工具链 clang-r383902b1 重编 5.4 nobakasu

### 2.1 工具链来源

AOSP 官方仓库 platform/prebuilts/clang/host/linux-x86，
分支 android11-qpr3-release @
7e2d7f3e8dba20760df041bf90ca5a15913631c8 的
clang-r383902b1.tar.gz（与阶段 3 clang-r416183 同渠道，
googlesource archive 下载，未用任何镜像站）：

- URL：https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/7e2d7f3e8dba20760df041bf90ca5a15913631c8/clang-r383902b1.tar.gz
- 大小 342,232,244 B，SHA256
  d16cffdb680781c1ac4b9e75f52c9b822fb10c0d7afb6e678e288d3e853565a8
- 解包于 build/toolchains/clang-r383902b1/（不入 git）。
- 版本串：`Android (6877366 based on r383902b1) clang version
  11.0.2 (https://android.googlesource.com/toolchain/llvm-project
  b397f81060ce6d701042b782172ed13bee898b79)`，LLD 11.0.2；
  与原厂 kernel 内编译器串逐字一致（含 llvm-project commit
  前缀 b397f81060ce），即原厂实际所用工具链。

### 2.2 源码状态核查（nobakasu 保证）

- build/odin-5.4-isolated-src **含 BakaSU**：KernelSU/ 副本、
  drivers/kernelsu 符号链接、drivers/Makefile+Kconfig 两行、
  fs/exec.c、fs/stat.c、fs/open.c、kernel/reboot.c 的手动钩子
  （阶段 4 集成）。与原厂 pristine 树 diff -rq 实测：除上述与
  阶段 2 生成的 odin-qgki_defconfig、kconfig 构建残留外，
  无其他文件差异。**不能**用它编 nobakasu。
- 现有 build/Image-5.4-qgki-nobakasu 是阶段 3 在 BakaSU 集成
  前用 clang-r416183 编的（SHA256 0ab01bb3…，与阶段 3 记录
  一致）；阶段 4 后 build/odin-5.4-qgki/.config 已含
  CONFIG_KSU=y，不可复用。
- 本次源码：build/odin-5.4-pristine-src =
  kernel/device/xiaomi-odin-5.4 @ f8240609 的副本（不含 .git，
  与阶段 3 隔离条件一致，版本串无 -g<hash> 后缀）；已断言
  四个钩子文件无 ksu_handle、无 KernelSU/ 目录，构建脚本
  scripts/build-5.4-odin-clang11.sh 内置同一守卫。
- config：阶段 2 odin QGKI .config
  （build/odin-5.4-defconfig/.config，无 KSU 项）为起点，
  与阶段 3 相同流程，olddefconfig 按 clang11 能力解析
  工具链相关符号；输出目录 build/odin-5.4-qgki-clang11，
  不覆盖现有产物。LTO_CLANG/CFI_CLANG/SHADOW_CALL_STACK
  全部保留，不关安全机制。

### 2.3 编译与打包结果

编译成功（scripts/build-5.4-odin-clang11.sh，MAKE_EXIT:0，
耗时 45m57s，4 核；日志 logs/stage05b-build-clang11.log）。
2987 个 CC 与 clang12 版同数；仅有 extract-cert OpenSSL 弃用
警告与 Kconfig 无类型警告，无 error。ThinLTO 链接 ld.lld
RSS 峰值约 4.1 GB，未 OOM。

- Image：build/odin-5.4-qgki-clang11/arch/arm64/boot/Image，
  另存 build/Image-5.4-qgki-nobakasu-clang11；
  38,531,584 B（clang12 nobakasu 38,466,048 B，+65,536 B），
  SHA256 726372a47aede66785dda3eeada56a112b051edc6a3fe5b21c9b41bd46036c17。
- 版本串：`Linux version 5.4.86-qgki (root@htch-runtime)
  (Android (6877366 based on r383902b1) clang version 11.0.2
  (…b397f81060ce…), LLD 11.0.2 …) #1 SMP PREEMPT`，
  编译器串与原厂一致。
- arm64 header：text_offset=0x80000、flags=0xa、magic ARM\x64，
  image_size=42,037,248（clang12 版 41,971,712），与原厂/
  clang12 版同构；Image 内 ksu_handle/KernelSU 字符串 0 命中。
- .config 与 clang12 版（build/odin-5.4-qgki/.config 去 KSU
  块）diff 仅三项：CC_VERSION_TEXT、CLANG_VERSION=110002、
  clang12 独有 CC_HAS_ASM_INLINE=y。RELR=y、INIT_STACK_NONE=y
  两版相同（与原厂 INIT_STACK_ALL_ZERO 的差异仍在，属下一
  变量）；QGKI/LTO_CLANG/CFI_CLANG/SHADOW_CALL_STACK 全开。
  即工具链是唯一实质变量。

打包 trimmed 无 footer，与 v2 nobakasu trimmed 同构：

| 文件 | 大小 | SHA256 |
|---|---|---|
| release/boot-odin-5.4-qgki-nobakasu-clang11-trimmed-v2b-untested.img | 58,736,640 | ac0106e353777ae0db1b88d79d8c5fe91863363a016a25ce35707ae37676416b |

结构校验（scripts/compare_bootimg.py，日志
logs/stage05b-verify-clang11.log）：header v3/1580、
os_version=0x1600015a、cmdline 空、kernel_size=38,531,584
（段 SHA256 与 Image 一致）、ramdisk 与原厂逐字节一致
（85edb62c…）、对齐填充全零、无 AVB footer、内容尾即文件尾；
与 v2 nobakasu trimmed（58,671,104 B）大小差 65,536 B，
恰为 kernel 大小差。未验证启动，禁止 flash。

## 3. 分支判定（什么结果下测哪个）

全部 fastboot boot 临时启动，禁止 flash；每步记录症状
（logo/震动/黑屏时长/重启恢复次数）与 fastboot 完整输出，
并回传 max-download-size 与槽位状态（见 flashing-guide v2
增补观察清单）。

| v2 结果 | 判定 | 下一步测 |
|---|---|---|
| CONTROL trimmed 通，nobakasu trimmed 通，bakasu trimmed 通 | 管线+内核+BakaSU 全通，v1 黑屏为 192 MiB 全填充问题 | 本预制镜像无需测；进 flash 决策（备份确认后） |
| CONTROL trimmed 通，nobakasu trimmed 黑 | 自编译内核本身（假设 3：工具链/INIT_STACK/闭源特性） | **5.4 nobakasu clang11 trimmed（本预制）**；通→工具链变量坐实，再以 clang11 重编 bakasu 版；黑→查 INIT_STACK_ALL_ZERO 等配置差异 |
| CONTROL trimmed 通，nobakasu 通，bakasu 黑 | BakaSU 钩子（假设 4） | 本预制无需测；查钩子 |
| CONTROL trimmed 黑 | 管线/trimmed/无 footer 本身不通（假设 1/2） | **CONTROL trimmed-avbfooter（本预制）**：通→footer 缺失坐实（假设 1），随后测 bakasu trimmed-avbfooter；黑→再测 **CONTROL 192MiB avbfooter（本预制）**：通→footer 须在分区尾/大小变量；黑→极简 blob 或 fastboot boot/ABL 行为问题（此镜像除 blob 极简化外即原厂重构），考虑备份确认后 flash boot_a 对照或查 ABL 日志途径 |
| 7.3 trimmed | 5.4 管线打通后再测 | 预期仍进不了系统，只看症状变化 |

注意：CONTROL footer 两版与 bakasu footer 两版是同一 footer
处理（极简 blob）；若 CONTROL trimmed-avbfooter 通而 bakasu
trimmed-avbfooter 黑，变量回到自编译内核/BakaSU，不再是 footer。
