# 阶段 6：5.4 clang11（原厂工具链）完整 modules 编译与原厂对照

日期：2026-12-26。负责人：Muse。
边界：CNB 临时容器编译、编完即回收本地；不刷机、未接触实机；
产物**已编译、未验证启动**，不声称可刷/可启动/可加载。

## 1. 构建输入（全部锁定校验）

| 项 | 值 |
|---|---|
| 源码 | MiCode/Xiaomi_Kernel_OpenSource `odin-r-oss`，HEAD `f82406097ede3943a96c08b95bd1f5b5149ee0f0` |
| BakaSU | `ed005f8dd0eef218ec2b8b7f06a22004797a9c09`，`KernelSU/` 副本 + `drivers/kernelsu -> ../KernelSU/kernel` |
| 补丁 | `patches/0002-bakasu-drivers-link.patch`（SHA256 `c30b9cef…d9d84`）+ `patches/0003-bakasu-manual-hooks.patch`（SHA256 `f905fa7c…b3fa3`），`git diff` 与两补丁内容逐行一致（仅文件顺序差，排序后完全相同）；改动文件恰为 drivers/Kconfig、drivers/Makefile、fs/exec.c、fs/open.c、fs/stat.c、kernel/reboot.c |
| .config | 本地 bakasu 配置（stage05c 输出），SHA256 `3ecdb8cd880e816a007dae44d8b770b6d894d6c3178459582b3858082463e41d`；olddefconfig 后哈希不变；`CONFIG_KSU=y`、`LTO_CLANG=y`、`CFI_CLANG=y`、`SHADOW_CALL_STACK=y`，`=m` 63 项 |
| 工具链 | clang-r383902b1，`Android (6877366 based on r383902b1) clang version 11.0.2`，与原厂 kernel 版本串一致 |
| 命令 | `make ARCH=arm64 O=out54 -j20 CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip CLANG_TRIPLE=aarch64-linux-gnu- CROSS_COMPILE=aarch64-linux-gnu- LLVM_IAS=1 HOSTCC=gcc HOSTCXX=g++ Image modules` |
| 结果 | `MODULES_EXIT=0`，modules 增量 19.2s 墙钟（384s user，Image 为上一 lane 同树同配置产物、未重编）；版本串 `5.4.86-qgki-gf82406097ede-dirty` |

注：CNB 上源码/BakaSU/补丁/.config/Image 由上一 lane 已备好，本阶段
逐项核验锁定值后只补编 modules，未重复克隆。`-dirty` 与
`-gf82406097ede` 来自 `CONFIG_LOCALVERSION_AUTO=y` 对 CNB 克隆的
git describe（补丁未提交）；本地 stage05c 同配置 Image 版本串为
`5.4.86-qgki`（无 git 描述），两者大小同为 38,728,192 B、哈希不同。

## 2. modules 数量与 clang12 对照

- clang11 产出 **99 个 .ko**，总大小 156,981,056 B（未 strip）。
- 与阶段 4 clang12（r416183）的 99 个 .ko **文件名集合完全一致**，
  无多无少；clang12 总大小 152,792,688 B，clang11 大约 4.19 MB
  （未 strip，含调试信息差异，不作等价性结论）。
- 大小差最大五项（clang12 → clang11）：msm_drm.ko
  46,216,208 → 47,566,440；camera.ko 31,547,264 → 32,389,752；
  q6_dlkm.ko 8,074,520 → 8,493,576；platform_dlkm.ko
  11,062,168 → 11,361,888；native_dlkm.ko 6,988,568 → 7,178,848。

## 3. 与原厂 vendor ramdisk 对照

对照脚本 `scripts/compare_modules.py`，原厂 `vendor_boot.img`
vendor ramdisk，完整输出 `logs/stage06-modules-compare-clang11.log`
（本地保留，不入 git）。

| 项 | 原厂 | clang11 自编译 | 差异说明 |
|---|---|---|---|
| vendor ramdisk .ko 总数 | 46（45 一阶段 + msm_drm） | 99（全量 modules） | 口径不同：自编译含 vendor_dlkm/odm 二阶段模块 |
| 45 个一阶段模块 | `lib/modules/5.4-gki/modules.load`，vermagic `5.4.86-gf9d99a97a122 …` | 全部缺失（45 MISSING） | 与阶段 4 clang12 结论相同：QGKI 配置中为 `=y` 内建，这批属 boot-gki 模块集，出厂即与 QGKI 内核并存；非 clang11 引入的差异 |
| msm_drm.ko | 4,281,616 B（strip 版），vermagic `5.4.86-qgki-gf9d99a97a122 SMP preempt mod_unload modversions aarch64` | 未 strip 47,566,440 B；`llvm-strip --strip-debug` 后 **4,236,384 B**，vermagic `5.4.86-qgki-gf82406097ede-dirty SMP preempt mod_unload modversions aarch64` | strip 后比原厂小 45,232 B（约 1.1%）；clang12 版 strip 后 4,233,576 B（小 48,040 B），clang11 与原厂量级一致且略更接近，未深究构建细节差 |
| vermagic（全部 99 个） | 两套：`5.4.86-gf9d99a97a122 …`（一阶段）与 `5.4.86-qgki-gf9d99a97a122 …`（msm_drm） | 单套 `5.4.86-qgki-gf82406097ede-dirty SMP preempt mod_unload modversions aarch64` | 后缀差异为 git describe 来源不同（原厂构建树 f9d99a97a122 vs 开源克隆 f82406097ede + 未提交补丁的 -dirty）；SMP/preempt/mod_unload/modversions/aarch64 标志一致。vermagic 不匹配意味着自编译 .ko 不能直接装进原厂内核，反之亦然，属预期 |
| 其余 98 个 .ko | 不在 vendor ramdisk（在 super 的 vendor 分区，未解包） | 有 | 与阶段 4 相同，不做逐项对照 |

## 4. 产物回收与哈希

回收至 `~/workspace/cnb-artifacts/2026-12-26/`（不入 git），
本地 sha256 与 CNB 侧逐项一致，汇总 `SHA256SUMS.txt`；
关键项另入 `checksums/stage06.sha256`。

| 文件 | 大小 | SHA256 |
|---|---|---|
| kmno4-Image-5.4-clang11-bakasu-cnb | 38,728,192 B | `9f86a92e3893424ea68042e520a4dbe00acd9a0966af13f1810c89f0a3096f57` |
| kmno4-54-clang11-modules.tar.gz（99 个 .ko，保留相对路径） | 40,633,875 B | `87ec0b37f6c1fcf07a510e07d81a0bfc90ad86f7908348e97a7566f7d28a56c7` |
| kmno4-54-clang11-modules-manifest.tsv（路径/大小/sha256/vermagic） | 18,297 B | `ca3dd0815b5b39ab8a3205e81d0f620432485f9069bb1ea6f05de709db39a678` |
| kmno4-msm_drm-clang11.ko（未 strip） | 47,566,440 B | `4d76431cfd2b83d5f26a43a5b2a834c26bb0fc2db30d695611843723498a4fb1` |
| kmno4-msm_drm-clang11-stripped.ko | 4,236,384 B | `cdb5f4ba4820bfba1bc47fd65d6e7b634f248221c3adcc9231b697c7272c45f3` |
| kmno4-54-clang11-modules-build.log | 5,149 B | `f097664a5063f4cac68838f4faf4699b6754dd421d100050559ba0785bd6eebf` |
| kmno4-54-clang11-bakasu.config | 190,737 B | `3ecdb8cd880e816a007dae44d8b770b6d894d6c3178459582b3858082463e41d` |
| Module.symvers | 832,148 B | `4e32742cedcaefc0ec2d018ab7d5824171531d843ebf6efaee8580a98c611d72` |
| modules.order | 3,703 B | `0e06e2cc846853442acf722a16bae53ad02f792cfe48ed01e8eb85150207b4ad` |

## 5. 未验证项

Image 与 99 个 .ko 均未验证启动/加载；msm_drm 与原厂大小接近
不证明可加载（vermagic 后缀不同、modversions CRC 未逐项对照）；
45 个一阶段模块在 QGKI 内核下的实机加载行为仍未验证（阶段 4
遗留）。下一步实机验证仍按 stage05b/c 判定表走 fastboot boot
对照，禁止 flash。
