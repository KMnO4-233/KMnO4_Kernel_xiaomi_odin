# 阶段 5：v1 双镜像黑屏诊断 + v2 对照镜像组

日期：2026-12-24。边界：全部本机只读分析与打包，未刷机、未接触实机；
产物均未验证启动。诊断脚本 scripts/compare_bootimg.py（逐字段对比），
日志 logs/stage05-compare-v1.log、stage05-avb-parse*.log、
stage05-ikconfig-diff.log、stage05-compare-v2.log、stage05-verify-v2.log。

## 0. 实机现象（用户回传）

- 两个 v1 镜像均 `fastboot boot` 临时启动：**无 Mi logo、有震动、卡黑屏**。
- 手动重启一次后卡在第一屏，再手动重启一次才进原系统。
- pstore 无日志。

解读：震动说明 bootloader 至少走到了启动交接附近（下载被接受、尝试
跳转）；无 logo 说明显示未被内核接管初始化，或内核极早期崩溃/挂死，
ABL 的 splash 未保留。两个内核（5.4 近原厂配置、7.3 骨架）同症状，
优先怀疑共同因素（打包尾部结构 / fastboot boot 方式），而非各自内核
逻辑。7.3 本就预期进不了系统，其黑屏对打包问题几乎无信息量；
5.4 黑屏才是关键信号。

手动重启后卡第一屏一次、再重启恢复：可能与 A/B boot 失败计数
（slot retry / boot_control 标记）或临时启动残留状态有关，也可能只是
失败启动后文件系统/模块状态的一次性恢复。下次测试后应核对
`getprop ro.boot.slot_suffix` 是否仍为 _a、fastboot
`getvar slot-retry-count:a` / `slot-successful:a`（见指南 v2 观察清单），
区分“槽位被标记失败”与偶然卡顿。临时启动不写分区，原系统最终恢复，
与现象一致。

pstore 无日志与原厂状态合并看：原厂系统下 /sys/fs/pstore 本就为空、
dmesg 无 ramoops 字样（阶段 4 已记录）。三种可能叠加：(1) ramoops
注册本身异常/未生效；(2) 本次是挂死而非 panic，长按电源的 PMIC
硬复位可能清掉 DDR 内容，ramoops 记录不存活；(3) 内核在 ramoops
初始化之前就死了。现阶段 pstore 不能作为黑屏定位手段，先靠对照组
实验分流。

## 1. 逐字段对比：header 无差异，尾部结构有关键差异

原厂 boot.img vs 两个 v1（scripts/compare_bootimg.py 实测）：

| 字段 | 原厂 | 5.4 v1 | 7.3.10 v1 |
|---|---|---|---|
| 文件大小 | 201,326,592 | 同 | 同 |
| kernel_size | 47,452,672 | 38,597,120 | 41,785,856 |
| ramdisk_size | 20,196,053 | 同（逐字节一致，sha256 85edb62c…） | 同 |
| os_version | 0x1600015a | 同 | 同 |
| header_size / version | 1580 / 3 | 同 | 同 |
| reserved[4] | 全 0 | 同 | 同 |
| cmdline | 空 | 同 | 同 |
| header 页 1580..4096 | 全 0 | 同 | 同 |
| kernel/ramdisk 对齐填充 | 全 0 | 同 | 同 |
| **内容后尾部** | **AVB vbmeta blob 896 B + AVB hash footer** | **全零，无 footer** | **全零，无 footer** |

原厂尾部结构（实测解析）：
- 内容末尾 67,657,728 处有 896 B 的 AVB vbmeta blob（magic AVB0，
  algorithm=0 即 NONE，auth 块 0、aux 块 640），内含 sha256 hash
  descriptor（partition=boot，image_size=67,657,728，salt 32 B，
  digest 已验算 = sha256(salt+image[:image_size])，匹配）及
  fingerprint/os_version/security_patch property。
- 文件最后 64 B 是 AVB footer（magic AVBf，version 1.0，
  original_image_size=67,657,728，vbmeta_offset=67,657,728，
  vbmeta_size=896）。
- vendor_boot.img、dtbo.img、boot-gki.img 同样都有 AVB hash footer；
  vbmeta 分区（algorithm=1 签名）里也有 boot/dtbo/vendor_boot 的
  hash descriptor。**v1 两个镜像都缺这一整套尾部结构**——这是打包
  管线与原厂的唯一结构差异（header 与段布局已排除）。

## 2. kernel 段解剖：无 appended DTB，大小差有解释方向

- 原厂 kernel 段内**无 DTB magic（d00dfeed）**，无 appended DTB；
  非压缩 arm64 Image（magic ARM\x64 @56，text_offset=0x80000，
  image_size=51,245,056 > 文件大小，差为 bss，正常）。
- 自编译 5.4：text_offset=0x80000、flags=0xa 与原厂一致；
  image_size=42,106,880。7.3.10：text_offset=0（上游新内核常态），
  flags=0xa；段内有 2 处 DTB magic（系内核内嵌测试/数据，非 appended
  板级 DTB，位置在段中部）。
- 原厂比自编译大 8,855,552 B 的原因方向（IKCONFIG 实测对比，
  diff 仅 41 项）：不是 DTB/压缩/多余段。配置差异包括工具链
  （原厂 clang 11.0.2 r383902b1，我们用 clang 12.0.4 r416183——
  阶段 3 工具链选择与原厂实际不一致）、原厂
  CONFIG_INIT_STACK_ALL_ZERO=y（我们 NONE）、原厂有小米闭源特性
  一组（MIGT/MIHW/MILLET/MI_RECLAIM/OEM_KERNEL/UFSGKI 等，开源树
  无此配置项）、我们有 CONFIG_RELR=y（原厂无）。字符串总量两边
  接近（约 3.25 MB）。大小差本身不构成启动障碍证据（image_size
  自洽），但工具链/INIT_STACK 差异是“内核本身”假设的一部分。
- vendor_boot header 实测：kernel_addr=0x8000、ramdisk_addr=0x1000000、
  dtb_addr=0x1f00000、tags_addr=0x100，cmdline 为原厂全套参数；
  v1 未动 vendor_boot/dtbo/vbmeta，组合与原厂一致。

## 3. fastboot boot 与 192 MiB 全填充

v1 内容实际只有约 59/62 MB，却零填充到 192 MiB。fastboot boot 需把
整个文件下载进 ABL 的下载缓冲区，`max-download-size` 实机值未知
（下次 `fastboot getvar max-download-size` 回传）；若 ABL 缓冲或
校验按 original_image_size/AVB footer 解析，全零尾部可能导致拒绝或
挂死。震动+黑屏与“下载被接受、交接后挂死”相容，但也不能排除
“下载截断/校验失败后 ABL 挂死”。trimmed 版（仅内容+对齐，
约 59 MB）把这一变量单独拿掉。

## 4. 黑屏假设排序与区分实验

1. **AVB hash footer 缺失**（ABL 即使解锁 orange 仍按 footer/vbmeta
   链解析或校验 boot 镜像，缺失即挂死）。证据：原厂所有启动相关
   镜像都有 footer，v1 是唯一缺失项；header/段布局已逐字节排除。
   区分：trimmed-avbfooter 版（footer 在文件尾）与 avbfooter 版
   （192 MiB、footer 在分区尾，与原厂同构）能启动而 trimmed 无
   footer 版不能 → 坐实。
2. **fastboot boot 下载大小/全填充问题**。证据：内容仅约 1/3，
   192 MiB 下载对 ABL 缓冲是压力；两镜像同大小同症状。
   区分：任一 trimmed 版能启动而 v1 不能，且无 footer 的 trimmed
   也能 → 是大小问题而非 footer。
3. **自编译 5.4 内核极早期挂死**（工具链 clang12 vs 原厂 clang11、
   INIT_STACK_ALL_ZERO 缺失、小米闭源特性缺失致驱动等待等）。
   证据：配置 diff 41 项真实存在；但同基线同配置流程，极早期全黑
   的先验不高。区分：CONTROL（原厂 kernel 重打包 trimmed）能启动
   而 5.4 nobakasu trimmed 不能 → 内核本身；下一步换原厂工具链
   clang-r383902b1 重编对照。
4. **BakaSU 钩子**。钩子点在 exec/stat/open/reboot 路径，不在极早期
   启动路径，先验低。区分：nobakasu 能启动而 bakasu 同构版不能。
5. **vendor_boot/dtbo 组合**。未改动且与原厂配套，先验最低；
   CONTROL 能启动即基本排除。
6. **7.3.10 内核本身**（DTS 骨架、无外设驱动、text_offset=0）：
   预期内失败，不参与打包问题归因；等 5.4 管线打通后再测 trimmed 版。

## 5. v2 对照镜像组（release/，均未验证启动）

打包脚本已扩展：`--pad-to 0` trimmed；`--avb-hash-footer` 生成与
原厂同构的 AVB hash footer（algorithm NONE vbmeta blob 896 B +
AVBf footer，digest 自洽已验算）。结构校验日志
logs/stage05-compare-v2.log / stage05-verify-v2.log；
哈希 checksums/stage05.sha256。CONTROL 与原厂 boot.img 前
67,657,728 B 逐字节一致（仅去掉尾部 blob/footer 与零填充），
是管线本身的最强对照。

| 文件 | 大小 | 用途 |
|---|---|---|
| boot-odin-CONTROL-stockkernel-repack-trimmed-v2-untested.img | 67,657,728 | 对照组：原厂 kernel+ramdisk，我们的管线重打包 trimmed 无 footer |
| boot-odin-5.4-qgki-nobakasu-trimmed-v2-untested.img | 58,671,104 | 隔离 BakaSU 变量 |
| boot-odin-5.4-qgki-bakasu-trimmed-v2-untested.img | 58,802,176 | v1 仅去零填充 |
| boot-odin-5.4-qgki-bakasu-trimmed-avbfooter-v2-untested.img | 58,803,136 | trimmed + AVB footer（文件尾） |
| boot-odin-5.4-qgki-bakasu-avbfooter-v2-untested.img | 201,326,592 | 与原厂同构：192 MiB + AVB footer（分区尾） |
| boot-odin-7.3.10-trimmed-experimental-v2-untested.img | 61,988,864 | 7.3 trimmed（5.4 管线打通后再测） |

建议测试顺序（全部 fastboot boot 临时启动，禁止 flash；细则见
flashing-guide-v1.md 的 v2 增补章节）：
1. CONTROL trimmed —— 先证管线+trimmed+无 footer 这条路通不通。
2. 5.4 nobakasu trimmed —— 证自编译内核。
3. 5.4 bakasu trimmed —— 证 BakaSU。
4. 若 1 黑屏：跳到 bakasu trimmed-avbfooter，再 avbfooter（192 MiB
   同构版），区分 footer 位置/大小。
5. 7.3 trimmed 最后，预期仍进不了系统，只看症状是否变化。

判定表：1 通 2 黑 → 内核本身（假设 3，换工具链重编）；1 黑、
footer 版通 → 假设 1；1 通 2 通 3 黑 → BakaSU（假设 4）；
全黑含 footer 同构版 → fastboot boot 本身/ABL 行为问题，
考虑改走 flash boot_a（备份已做的前提下）或查 ABL 日志途径。
