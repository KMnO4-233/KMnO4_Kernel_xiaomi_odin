# 阶段 3：首个可编译里程碑（7.3 研究轨 + 5.4 保底轨对照）

日期：2026-12-23。负责人：Muse。
边界：不刷机、未接触实机、不运行固件内脚本/二进制。
**本阶段所有产物均未验证启动，不声称可刷/可启动。**

## 1. 研究轨 A：Linux 7.3.10 + odin DTS 骨架 + config fragment

### 1.1 odin 板级 DTS 骨架

新增 `arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts`（上游克隆内，
以 patch 形式存 `patches/0001-arm64-dts-qcom-add-xiaomi-odin-board-skeleton.patch`），
并在 qcom DTS Makefile 注册 `sm8350-xiaomi-odin.dtb`。

只包含有证据的节点：
- `model = "Xiaomi MIX 4 (odin)"`，`compatible = "xiaomi,odin", "qcom,sm8350"`
  （`xiaomi,odin` 为项目本地 compatible，未向上游注册；实机型号/代号
  经用户截图确认，stock dtbo[39] model 为
  "Odin based on Qualcomm Technologies, Inc SM8350"）。
- 空 `aliases`/`chosen`，注释说明 debug UART 与 bootargs 来源未确认，
  不臆造。
- `reserved-memory/ramoops@b0000000`：reg 0xB0000000/4 MiB，
  console-size/pmsg-size 各 2 MiB。依据原厂 5.4
  `fs/pstore/ram.c` 写死地址 + `ramoops_memreserve=4M`
  （console/pmsg 各半、dump_oops=1）。**候选布局，未实机验证**
  （DECISIONS D8）；上游无 `ramoops_memreserve` early param，
  DT 节点是上游等价机制。
- 无任何外设节点（显示/触控/相机/音频/WLAN/充电/PMIC dtsi 均未加），
  待逐项以 stock overlay DT 证据推进。stock 的多 base DTB +
  overlay DTBO 选板逻辑未复现，注释已明示。

### 1.2 GKI 风格 config fragment

`configs/odin-7.3.fragment`，叠加在 arm64 defconfig 上，每项注明理由：
- `LOCALVERSION="-KMnO4-odin"`（版本标识 7.3.10-KMnO4-odin，与真实基线一致）
- `ARCH_QCOM=y`（显式锁定）
- PSTORE/RAM/CONSOLE/PMSG/FTRACE 全 =y（原厂 QGKI 前四项全 =y；
  defconfig 中 RAM=m、CONSOLE/PMSG 未开，模块化 ramoops 抓不到早期崩溃）
- `CMDLINE="ramoops_memreserve=4M"` + `CMDLINE_EXTEND=y`
  （与原厂一致保留；该参数上游不存在、实际 inert，fragment 内已警告，
  真正机制是 DT ramoops 节点）
- `LTO_NONE=y`（本机 ~7.8 GiB 内存，关 Full/Thin LTO 保编译可完成）

### 1.3 编译

脚本 `scripts/build-7.3-odin.sh`，命令核心：

```
make ARCH=arm64 LLVM=1 O=build/linux-7.3.10-odin defconfig
scripts/kconfig/merge_config.sh -m -O build/linux-7.3.10-odin \
    build/linux-7.3.10-odin/.config configs/odin-7.3.fragment
make ARCH=arm64 LLVM=1 O=build/linux-7.3.10-odin olddefconfig
make ARCH=arm64 LLVM=1 O=build/linux-7.3.10-odin -j4 \
    Image qcom/sm8350-xiaomi-odin.dtb
```

工具链：clang/LLD 23.1.8（/usr/lib/llvm-23/bin 补 llvm-objcopy/nm/readelf），
gcc 13.3.0（host），Make 4.3；flex 2.6.4 / bison 3.8.2 / m4 1.4.19 /
bc 1.07.1 为隔离解包（build/host-tools/，bc 本阶段同法补齐，
`apt-get download bc` 后 dpkg-deb -x，未系统安装；
bison 需 BISON_PKGDATADIR + M4 环境变量指向隔离目录）。

源码：linux-7.3.10 @ ea5adf2e9e933a41805de530979d773340ee0cc0 + 上述 DTS patch。

结果：见 §3（编译完成后填入产物大小/SHA256/耗时）。

## 2. 保底轨 B：5.4 QGKI 全量编译对照

工具链：原厂 `build.config.common` 指定
`prebuilts-master/clang/host/linux-x86/clang-r416183`。
本阶段从 AOSP 官方仓库下载对应预编译：
`platform/prebuilts/clang/host/linux-x86` @ 7094e5df5e701d98ad2b7cf8959cb64ed79d4010
的 `clang-r416183.tar.gz`（427 MiB，SHA256
0ee3b5a701a9e7681a7fc48b604bef4789951a0de11b556aaf83ab57dfa8d6b3，
解包于 build/toolchains/clang-r416183/，clang 12.0.4
"Android (7211189, based on r416183)"）。不入 git。

配置：阶段 2 生成的 odin QGKI .config（与原厂 IKCONFIG 仅 68 行 diff）。
注意原厂配置含 LTO_CLANG + CFI_CLANG + SHADOW_CALL_STACK，
链接阶段内存压力大；如 OOM/失败如实记录，不关安全机制凑编译
（降级方案须单独决策并记录）。

结果：见 §3。

## 3. 结果：两轨 Image 均编译成功（未验证启动）

### 3.1 研究轨 A（7.3.10）成功

- 产物：`build/linux-7.3.10-odin/arch/arm64/boot/Image`
  41,785,856 B，SHA256
  `a0c7b406fe77b19c539d254e6949a12c0e6cdeb68c5514571cd50743a2e23797`；
  `sm8350-xiaomi-odin.dtb` 69,737 B，SHA256
  `dfe56a055fda0bb64dc2eb9a8912b84004ed68b07d4454563f59857ce6fb3b24`
  （checksums/stage03.sha256）。
- 版本串：`Linux version 7.3.10-KMnO4-odin-dirty`（-dirty 因上游克隆
  内有未提交 DTS patch，patch 已存档 patches/0001，可复现）。
- .config：=y 3311 / =m 1538；LOCALVERSION/ARCH_QCOM/PSTORE 家族/
  CMDLINE/LTO_NONE 与 fragment 一致。两处 fragment 修正（已回写）：
  `CMDLINE_EXTEND` 在 7.3 已改名 `CMDLINE_FROM_BOOTLOADER`；
  `PSTORE_FTRACE` 因依赖 FUNCTION_TRACER 未启用被 olddefconfig 丢弃，
  本里程碑不启用（开启会全树改 codegen），fragment 已注明。
- 过程插曲（日志 logs/stage03-build-7.3.log）：首跑缺 llvm-objcopy/
  nm/readelf（PATH 未含 /usr/lib/llvm-23/bin）导致 vdso-offsets.h
  生成为空文件，后续 signal.o 编译报错；删除空生成文件后增量续编
  成功。中途一次运行时重启中断编译，增量续编完成。
  最终一段 make 耗时 49m02s（4 核共享 CPU，defconfig 体量大）。

### 3.2 保底轨 B（5.4 QGKI）成功

- 产物：`build/odin-5.4-qgki/arch/arm64/boot/Image` 38,466,048 B，
  SHA256 `0ab01bb3a579b9fb2a0172a74f8463ab370331e962eb1239a50958b0d14fcdf7`。
- 对照原厂：boot.img 内核 47,452,672 B、版本串
  `5.4.86-qgki-gf9d99a97a122`；自编译 Image 38,466,048 B
  （小约 9.0 MB），版本串 `5.4.86-qgki`（无 -g<hash>，因
  LOCALVERSION_AUTO 在隔离源码无 git 描述）。大小差异原因未深究
  （可能含原厂构建的模块/配置细节差异），不据此声称等价。
- .config：=y 1903 / =m 63；QGKI/ARCH_LAHAINA/LTO_CLANG/CFI_CLANG/
  SHADOW_CALL_STACK/PSTORE 全开，未关任何安全机制。
  ThinLTO 链接 ld.lld RSS 约 2.9 GB，本机内存可用一度只剩约 100 MiB，
  未 OOM。modules 未单独编译（任务要求 Image/modules 至少其一，
  已满足；63 个 =m 的模块编译留待保底轨打包阶段）。
- 过程插曲（日志 logs/stage03-build-5.4.log）：syncconfig 交互提问
  需 stdin 重定向 /dev/null；缺 cpio 导致 IKHEADERS 的
  gen_kheaders.sh 失败，host 无 cpio 包候选、apt 更新过慢，
  改用最小 pass-through shim（build/host-tools/root/usr/bin/cpio，
  仅支持 `cpio --quiet -pd DEST`，非通用替代）后增量续编成功。
  MODPOST 两条 static EXPORT_SYMBOL 警告（embms/tsens），原厂代码
  固有，非本阶段引入。

### 3.3 未验证项

两轨均**未验证启动**，未打包 boot.img，未刷机、未接触实机。
7.3 Image 无任何 odin 外设驱动支持（DTS 骨架），即使打包也
预期无法正常进入 Android；其价值是编译里程碑与后续移植基线。
5.4 Image 与原厂大小/版本串差异未解释清，刷写前须先完成
备份清单（docs/backup-recovery.md）并取得用户单独授权。
