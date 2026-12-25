# KMnO4-Kernel 可行性评估（阶段 0，未开工）

日期：2026-12-23
负责人：Muse（本机环境核查）
任务书：docs/开发任务书_v1.3.txt

## 已核实的事实

- Linux 7.3 是真实版本：2026-10-18 发布，稳定线已到 7.3.10（2026-12-19）。
  - stable 仓库 tag v7.3 -> 091b06388b117fefdcb63336ac09956a4914b961
  - stable 仓库 tag v7.3.10 -> b91e0e378a9a4fe3738e381f1c0a64422ac64cd3
  - （git ls-remote 实测，2026-12-23）
- Xiaomi 官方 odin 分支存在：
  - MiCode/Xiaomi_Kernel_OpenSource refs/heads/odin-r-oss
    -> f82406097ede3943a96c08b95bd1f5b5149ee0f0（git ls-remote 实测）
  - 该分支为 Android R / LA.UM.9.14 LAHAINA 基线，社区 odin 内核至今仍是 Linux 5.4
    （如 5.4.302 自定义内核、LineageOS 23/24 仍标注 ROM Kernel: Linux 5.4）。
- Android GKI：a18-7.3 分支按 AOSP 公布的节奏 2027-05 才开始；
  现在没有已冻结 KMI 的 android*-7.3 ACK 分支，只能用 android-mainline（滚动）或上游 7.3 + 自行移植 ACK 补丁。
- BakaSU 仓库可达：github.com/Baka-SU/BakaSU HEAD -> ed005f8dd0eef218ec2b8b7f06a22004797a9c09
  （具体集成要求待阶段 1 按官方指南核对，未验证与 7.3 的兼容性）。

## 本机环境（实测）

- 4 核 CPU，内存总量约 7.8 GiB（可用量波动大），磁盘可用约 149 GB
- clang 23.1.8、gcc 13.3.0、git 2.43.0、python 3.12.3、ld.lld / llvm-ar 可用
- 无 aarch64-linux-gnu-gcc（可用 clang --target=aarch64-linux-gnu 交叉编译，需阶段 1 验证）
- 无 mkbootimg / unpack_bootimg（需从 AOSP system/tools/mkbootimg 获取或自备脚本）
- 结论：能做源码调查、静态分析、arm64 内核编译（关 LTO 或 ThinLTO，单次全量编译会比较慢）、
  镜像打包与结构检查；Full LTO 大概率内存不足，不承诺。

## 难度判断（诚实版）

能办到的（有把握）：
1. 阶段 1-2：拉源码/固件、记录 commit 与 SHA256、解析 boot/vendor_boot/dtbo、
   驱动清点与分类、SM8350-AC 频率/OPP/热管理核对、兼容性矩阵框架。
2. 在 5.4 原厂基线上做可刷版本：BakaSU 集成、pstore/ramoops 配置核查、
   boot.img 打包——这是社区已验证的路线，成功率最高，可作为保底交付。
3. 上游 7.3 arm64 通用内核编译、GKI 风格配置整理、模块清单与 KMI 检查脚本。
4. 全部文档、交接包、构建脚本、校验和与可复现流程。

难、且不能承诺的：
1. 把 5.4 的高通 LAHAINA vendor 驱动栈（display/camera/audio/wlan/dataipa/KGSL 等 techpack）
   完整移植到 7.3 并在原厂 Android 11/13/14 Vendor 上全功能运行。
   这是跨 6 年内核 API 的移植，闭源组件（相机、屏下前摄、基带相关 HAL 等）
   依赖旧内核接口，业界通常需要厂商团队数月；单人/Agent 分阶段只能做到
   「能编译 / 部分驱动原型 / 逐步点亮」，不能保证相机、GPU、基带等全功能。
2. 真 GKI：odin 原厂是 5.4 非 GKI 架构，vendor 模块与 7.3 KMI 不兼容，
   模块必须全部随新内核重编，闭源 .ko 无法直接复用。
3. 实机验证：本机没有 MIX 4 实机。刷写、启动、pstore 掉电保留等
   必须由用户在有备份/恢复方案时执行并回传日志，我负责分析与迭代。

## 建议路线（双轨）

- 保底轨（先交付可用成果）：5.4 原厂基线 + BakaSU + pstore 核查 + boot 打包，
  以 Android 14（HyperOS OS1.0.8.0.UKMCNXM）为首要基准。
- 研究轨（长期目标）：7.3 上游基线 + 驱动清点/分类 + 逐个子系统移植原型，
  每阶段以「已编译未验证 / 实验性」如实标注，不伪造启动结果。
- 两轨共用同一仓库与文档体系，阶段交接按任务书第十七章执行。

## 待用户确认

1. 是否按双轨路线启动阶段 1（环境与源码基线，只调查不刷机）？
2. 是否有 MIX 4 实机可配合测试？当前系统版本 / Bootloader 是否已解锁？
3. 固件与源码下载量较大（数 GB 级），是否允许在本机下载三套 odin 固件
   （建议先只下 Android 14 一套）？
4. GitHub 仓库由用户提供还是先本地仓库、后推送？
