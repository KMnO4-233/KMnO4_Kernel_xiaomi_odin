# 阶段 8A：vendor_boot 配套打包 + dtbo overlay 分析

日期：2026-12-26。边界：全部本机只读解析与打包，未刷机、未接触实机，
未运行固件内任何二进制/脚本。**全部产物未验证启动，禁止直接 flash**；
vendor_boot/dtbo 无法像 boot 那样 `fastboot boot` 临时启动，实机测试
必然涉及写分区，须先按 backup-recovery 清单备份并取得明确确认。
脚本 `scripts/pack_vendor_boot_stage08.py`（确定性打包，重跑哈希一致），
哈希 `checksums/stage08.sha256`。工具：系统无 dtc/fdtoverlay，用本机
7.3 构建树 host 工具 `build/linux-7.3.10-odin/scripts/dtc/{dtc,fdtoverlay}`
（DTC 1.7.2，我们自己编译的，非固件内容）。

## 1. 原厂 vendor_boot header v3 全字段（实测，与 stage02 核对）

文件 100,663,296 B（96 MiB = 分区大小，rawprogram vendor_boot_a/b
24576×4096），sha256 `30f11d47…be82`。

| 字段 | 值 |
|---|---|
| magic / header_version | `VNDRBOOT` / 3 |
| page_size | 4096 |
| kernel_addr | 0x8000 |
| ramdisk_addr | 0x1000000 |
| vendor_ramdisk_size | 1,833,086（gzip→7,899,136，60 条目） |
| cmdline[2048] | 425 B，见下 |
| tags_addr | 0x100 |
| name[16] | 全零 |
| header_size | 2112（header 页 2112..4096 全零） |
| dtb_size | 5,149,991 |
| dtb_addr | 0x1f00000 |

布局：header 页 @0，ramdisk @4096（对齐后 DTB @1,839,104），
DTB 结束 6,989,095，内容对齐结束 **6,991,872**。段 sha256：
ramdisk `e20b9072…dd64`，dtb 区 `2756f426…9b69`，对齐填充全零。

cmdline 全文（**已含** `console=ttyMSM0,115200n8`，任务书"加 console"
实为保留项，无需重复添加）：

```
console=ttyMSM0,115200n8 androidboot.hardware=qcom androidboot.console=ttyMSM0 androidboot.memcg=1 lpm_levels.sleep_disabled=1 video=vfb:640x400,bpp=32,memsize=3072000 msm_rtb.filter=0x237 service_locator.enable=1 androidboot.usbcontroller=a600000.dwc3 swiotlb=0 loop.max_part=7 cgroup.memory=nokmem,nosocket pcie_ports=compat loop.max_part=7 iptable_raw.raw_before_defrag=1 ip6table_raw.raw_before_defrag=1 buildvariant=user
```

与 stage02 §8.2 核对：一致。两处更正/补充：
1. 一阶段 .ko 是 **45 个**（`lib/modules/5.4-gki/`，modules.load 45 行）
   + `lib/modules/msm_drm.ko`，共 46；stage02 写的"40 个"是错的
   （与阶段 1 更正记录一致）。
2. DTB 区不是"11 个 base + 173 B 尾填充"：第 12 段是 173 B 的合法
   FDT，只有根节点 `qcom,rtic-id=<1>` + `MP_DATA`（RTIC 数据块），
   非 base DTB。11 个 base 依次 Lahaina V2.1/V2/v1、LahianaP
   V2.1/V2/v1、Shima、YUPIK-IOT、Yupik、YUPIKP-IOT、YupikP，
   每个都有 `__symbols__`（base0 有 1452 个符号）、`qcom,msm-id`、
   `qcom,board-id=<0 0>`。stage02 其余数字（ramdisk/dtb 大小、
   dtb_addr、cmdline 含 hardware=qcom、不含 ramoops_memreserve）无误。

AVB 尾部（原厂实测，digest 已验算匹配）：
- vendor_boot：内容后 @6,991,872 有 **640 B** vbmeta blob
  （256 头 + 384 aux，algorithm NONE，desc 360 B = hash 描述符
  partition=vendor_boot/image_size=6,991,872 + fingerprint property），
  footer @96MiB-64（AVBf v1.0，orig=vbmeta_offset=6,991,872，
  vbmeta_size=640），中间全零。注意 boot 的 blob 是 896 B
  （aux 640），vendor_boot/dtbo 是 640 B（aux 384），别混。
- dtbo：文件 16 MiB、分区 **24 MiB**，footer 在**文件尾**而非分区尾
  （orig=15,156,808，vbmeta_offset=15,159,296=align(orig)，blob 640 B）。
- vbmeta 分区（签名，algo SHA256_RSA2048）含 boot/dtbo/vendor_boot
  hash 描述符，image_size 分别 67,657,728 / 15,156,808 / 6,991,872。
  解锁状态下 ABL 实际校验强度未实机验证（stage05 假设①未定论）。

## 2. vendor ramdisk 盘点（60 条目）

- 目录 4：`first_stage_ramdisk/`、`lib/`、`lib/modules/`、
  `lib/modules/5.4-gki/`（mode 40755，uid/gid 0，mtime 0）。
- 非模块文件 10：`first_stage_ramdisk/fstab.default`（6543 B）、
  `fstab.emmc`（5492 B）；`lib/modules/5.4-gki/` 下
  modules.alias/dep/load/softdep（7304/4390/717/89 B）；
  `lib/modules/` 下同名四件（675/25/11/55 B，load 只有 msm_drm.ko）。
- .ko 46：5.4-gki 下 45 个（clk/pinctrl/qnoc/ufs/smmu/rpmh 等，
  vermagic `5.4.86-gf9d99a97a122`）+ `msm_drm.ko` 4,281,616 B
  （vermagic `5.4.86-qgki-…`）。无 init、无其他文件——
  vendor ramdisk 只是 fstab + 一阶段模块，init 本体在 boot ramdisk。

## 3. 打包方案

DTB 一律换我们的 odin DTB（82,944 B，sha256 `ebad4717…d1ec`，已核对），
header 字段除 ramdisk_size/dtb_size/cmdline 外与原厂逐项相同。
cmdline = 原厂 425 B 原样保留 + 追加
` earlycon=qcom_geni,0x0098c000 loglevel=8 ramoops.dump_oops=1`（共 486 B）：
- console/androidboot.hardware 已在原厂串内，不重复加；
- `ramoops_memreserve` 是 5.4 下游 hack，**不加**；7.3 靠 DT
  `/reserved-memory/ramoops@b0000000`（reg 0xB0000000/4MiB，
  console/pmsg 各 2MiB，无 record-size）。`ramoops.dump_oops=1`
  是上游真实参数（fs/pstore/ram.c），仅把 DT 默认
  max_reason=KMSG_DUMP_OOPS 显式化；
- earlycon 地址 0x98c000 是原厂 DT serial0（qcom,qup_uart@98c000，
  status ok）；我们的 DTB 里 serial@98c000（qcom,geni-debug-uart）
  为 **disabled**、aliases 为空、chosen 无 stdout-path，
  `console=ttyMSM0` 在 7.3 上也无已启用串口节点对应——
  earlycon 能否出字取决于 ABL 是否已配时钟/pinctrl，未验证。

A 版（nomodules）：删全部 46 个 .ko；保留目录结构与两个 fstab
（逐字节原样）；两处 modules.load/dep/alias/softdep **保留文件但清空**
（0 B）。理由：init 一阶段按 modules.load 清单加载，清单引用不存在的
.ko 只会逐个报错；空清单是明确的"不加载"，且保留文件存在性避免
init 因缺文件走其他分支（该分支行为未实机验证，属保守选择）。
新 ramdisk gzip 2,184 B（cpio 14 条目/14,336 B，确定性 gzip mtime=0）。

B 版（stockramdisk，对照）：ramdisk 段与原厂逐字节一致。
预期后果（静态推断，未实机验证）：7.3 内核 vermagic 与 5.4 .ko
不匹配且 CONFIG_MODULE_FORCE_LOAD 未开，46 个模块应全部以
version-magic mismatch 被拒（finit_module 失败、init 逐个打日志）；
是否导致一阶段 init 中止未验证（AOSP 行为是记录错误后继续，
但小米 init 改动未知）。msm_drm 加载失败意味着无厂商显示驱动，
与 7.3 现状（DRM_MSM=m 且不在 ramdisk、mdss disabled）叠加，
黑屏预期不变。B 版价值仅在隔离"ramdisk 本身/模块加载失败"
是否改变启动症状。

footer 方案：blob 仿原厂 vendor_boot/dtbo 尺寸 640 B
（aux 384，algorithm NONE，单 hash 描述符，desc 208/200 B），
不写 fingerprint property（不冒充原厂构建），release 串
`KMnO4-stage08`，salt 确定性派生（原厂 avbtool 为随机）以便复现。
三种形态：trimmed 无 footer；trimmed+footer（blob+footer 在文件尾）；
同构版（vendor_boot 填到 96 MiB、footer 在分区尾；dtbo 填到
16 MiB 文件尾，与原厂文件同尺寸）。**关键区别**：vendor_boot/dtbo
只能 flash 不能临时启动，trimmed 文件刷入后分区尾部是旧数据，
文件尾 footer 大概率不被按分区尾读 footer 的 libavb/ABL 找到；
同构版才是与原厂布局一致的形态。trimmed 版保留是为对照
stage05 的大小/footer 变量，不是推荐刷写形态。

## 4. 产物（release/，全部 experimental-untested）

| 文件 | 大小 | sha256 前缀 |
|---|---|---|
| vendor_boot-odin-7.3dtb-nomodules-trimmed-…img | 94,208 | 0b5f47ed |
| vendor_boot-odin-7.3dtb-nomodules-trimmed-avbfooter-…img | 94,912 | ff10af6f |
| vendor_boot-odin-7.3dtb-nomodules-avbfooter-96MiB-…img | 100,663,296 | 8d30d454 |
| vendor_boot-odin-7.3dtb-stockramdisk-trimmed-…img | 1,925,120 | 7df6bf0a |
| vendor_boot-odin-7.3dtb-stockramdisk-trimmed-avbfooter-…img | 1,925,824 | c72502e8 |
| dtbo-odin-emptyoverlay39-trimmed-…img | 14,762,186 | c01fd34e |
| dtbo-odin-emptyoverlay39-trimmed-avbfooter-…img | 14,766,784 | a1926b65 |
| dtbo-odin-emptyoverlay39-avbfooter-16MiB-…img | 16,777,216 | d3393c5f |

全哈希见 checksums/stage08.sha256。结构校验（独立脚本复核）：
header 字段、段哈希（DTB 段=我们的 DTB、B 版 ramdisk 段=原厂、
A 版 cpio 14 条目 0 个 .ko）、对齐填充全零、footer 字段与
digest=sha256(salt+image[:orig]) 全部通过；大小均 ≤ 分区
（vendor_boot 96 MiB / dtbo 24 MiB）。重跑打包脚本哈希不变。

## 5. dtbo overlay 分析（dtbo[39]）

dtbo.img：magic 0xd7b7ab1e，total 15,156,808，header 32，entry 32×58，
page 4096，version 0；条目 id/rev/custom 全零，选板靠 FDT 根属性。
dtbo[39] @9,524,667，394,893 B，sha256 `b74c7ee9…a0e8b`，根属性
model="Odin based on Qualcomm Technologies, Inc SM8350"、
compatible=qcom,lahaina-mtp/lahaina/mtp、qcom,board-id=<0x10008 0>、
xiaomi,board-id=<7 0>（无 qcom,msm-id）。

overlay 结构：**122 个 fragment**，全部用 `target=<0xffffffff>`
+ `__fixups__` 符号引用（无 target-path）；`__fixups__` 125 个标签、
434 个引用点；`__symbols__` 387 个；`__local_fixups__` 258 处；
__overlay__ 子树共 1097 个节点、8558 个属性。fragment 目标
（经原厂 base0 符号表解析，48 个不同路径）分组：
mdss_mdp（/soc/qcom,mdss_mdp@ae00000）×47（各面板节点+connectors）、
soc（/soc）×9、thermal_zones ×8、spmi_bus ×6、tlmm ×4、
battery_charger ×3、bolero/lahaina_snd/q6core ×2，其余 39 个各 ×1
（sde_dsi_active/suspend、qupv3 各 i2c/spi、sdhc_2、ufsphy_mem、
ufshc_mem、usb0/usb1/各 phy、lpi_tlmm、cam_cci0/1、cci0-3
active/suspend、fsa4480、L11C、sde_dp、pcie1、wil6210 等）。
125 个 fixup 标签全部能在原厂 base0 符号表中解析（缺失 0）。

对照我们的 DTB：650 节点，**无 `__symbols__`**，根无
qcom,msm-id/qcom,board-id，路径体系不同（/soc@0、/thermal-zones
在根下、spmi@c440000、pinctrl@f100000 等），48 个 fragment
目标路径在我们的树里**逐字存在 0 个**。本地模拟（fdtoverlay）：
- 原厂 base0 + dtbo[39] → 成功（819,023 B，4075 节点）【对照组】；
- 我们的 DTB + dtbo[39] → **失败** exit 1，
  `FDT_ERR_BADOFFSET / base blob does not have a '/__symbols__' node`。
即叠加在第一步符号解析就整体失败，不是部分失败。即使将来给
我们的 DTB 加 -@ 符号，125 个下游标签（tlmm/spmi_bus/mdss_mdp/
BOB/S12B/cci*_active…）在上游 DTS 里也基本不存在同名标签，
且 overlay 节点是下游 binding（qcom,mdss_dsi_* 面板、
qcom,pmic_glink 等），叠上去对 7.3 也无驱动消费。

结论：**保留原厂 dtbo + 换我们的 DTB 是最差组合**——ABL 选中
dtbo[39] 后大概率在 overlay 应用处失败，其后果（拒绝启动 /
忽略 overlay 继续 / 挂死）无证据、须实机验证，且与 stage05
黑屏变量叠加后无法归因。推荐方案：空 overlay dtbo（已打包，
见 §4）：58 条目与原厂逐条目相同，仅 [39] 换成 271 B 最小 FDT
（根属性 model/compatible/board-id 原样复制，无 fragment/
__fixups__/__symbols__），选板逻辑不变、叠加为空操作；
fdtoverlay 验证：我们的 DTB + 空 overlay 成功，原厂 base0 +
空 overlay 成功，dtc 反编译正常。其他方案（给 DTB 补符号表
硬叠、删 dtbo 分区内容）均不推荐：前者标签对不上，后者改变
ABL 选板路径且不可逆性更高。

另一个独立风险：我们的 DTB 根无 qcom,msm-id/board-id，
ABL 在 vendor_boot 的多 DTB 拼接中按 msm-id/board-id 选 base；
单 DTB 且无此属性时 ABL 是直接用、跳过还是拒绝，未验证。
这可能比 overlay 更靠前地决定成败，实机前应考虑给 DTB 补
qcom,msm-id（lahaina v2.1 的 <0x19f 0x20001 …>）/board-id 的
对照变体（本任务按要求 DTB 原样使用，未改）。

## 6. 未验证项

- 全部产物未实机验证：ABL 对单 DTB（无 msm-id/board-id/RTIC 段）
  的选板行为、空 overlay dtbo 的接受度、trimmed 刷写后分区尾
  旧 footer 的影响、解锁下 AVB 校验强度，均未知。
- A 版空 modules.load 时一阶段 init 的确切行为；B 版 46 个模块
  加载失败是否中止 init。
- cmdline 追加项（earlycon/loglevel/ramoops.dump_oops）与 ABL
  自行追加/改写 cmdline 的合并结果；串口节点 disabled 下
  console/earlycon 是否有输出；ramoops DT 节点跨重启保留
  （record-size 缺失对 dmesg 记录的影响）。
- fstab 指向的 super/逻辑分区在 7.3 下的一阶段挂载行为
  （UFS 已内建但未实机验证）。
- 建议实机顺序（须备份+确认后）：先同构版组合
  （vendor_boot A 96MiB + dtbo 空 overlay 16MiB）与 7.3 boot
  trimmed 版配对，只改 vendor_boot/dtbo 一组变量；
  trimmed/footer 对照等同构版有结果后再分流。
