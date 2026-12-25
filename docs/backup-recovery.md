# 备份 / 救砖清单（定案版，基于 Android 11 固件实测）

日期：2026-12-23（阶段 2 补完）。依据：固件
`odin_images_V12.5.12.0.RKMCNXM_20211021.0000.00_11.0_cn_0d71adc934.tgz`
实测清单 + `images/rawprogram*.xml` / `partition.xml` 分区表。
**任何刷写前仍须用户单独明确授权**；本清单只是定案备份范围与恢复路径，
不构成刷写许可。不声称任何自制镜像可刷/可启动。

## 1. 实测分区结构要点

- A/B 双槽（boot_a/boot_b、vendor_boot_a/b、dtbo_a/b、vbmeta_a/b、
  vbmeta_system_a/b、abl/tz/hyp/modem/bluetooth/dsp/xbl 均双槽）。
- **无独立 recovery 分区**：recovery 在 boot.img 的 ramdisk 内
  （898 个 cpio 条目，含 init.recovery.qcom.rc 与 MIUI 恢复 UI 资源）。
- 分区容量（rawprogram 实测）：
  boot 192 MiB、vendor_boot 96 MiB、dtbo 24 MiB（镜像 16 MiB）、
  vbmeta / vbmeta_system 各 128 KiB、super 约 8.5 GiB（sparse）、
  cust 2 GiB、persist/persistbak 各 64 MiB、metadata 16 MiB、misc 4 MiB。
- 固件包内 `boot.img`（192 MiB，QGKI 内核）刷入 boot_a；
  `boot-gki.img`（96 MiB，纯 GKI 内核）**不在 rawprogram/partition 清单中**，
  不是线刷默认镜像，勿误刷。
- super.img 未解包（按边界）；vendor/odm 等逻辑分区在 super 内。

## 2. 刷写前必须备份（实机侧，用户执行或授权后执行）

优先级 1（内核测试直接相关，缺一不可）：
- 当前槽位信息（fastboot getvar current-slot / slot-successful 等只读查询）
- boot_<当前槽>、vendor_boot_<当前槽>、dtbo_<当前槽>、
  vbmeta_<当前槽>、vbmeta_system_<当前槽>
- 上述备份文件各自 SHA256，并与本仓库 checksums/sources.sha256 中
  固件原厂镜像哈希对照（不一致须先查明原因，如已被修改过）

优先级 2（救砖完整性）：
- 另一槽位的 boot/vendor_boot/dtbo/vbmeta（确认其是否可启动）
- persist（64 MiB，含传感器/校准数据，线刷包不含 persist 镜像，
  丢失不可由官方包恢复）、persistbak
- modemst1/modemst2、fsg 等 EFS 相关分区（如工具可读；线刷包不含）
- misc、metadata（小分区，顺手备份）

不要求整机备份 super/userdata（备用机、无重要数据前提下），
但用户须再次确认机内无重要数据后才可刷写。

## 3. 恢复路径（由轻到重）

1. 刷回原厂 boot/vendor_boot/dtbo/vbmeta（同槽位），用固件包内镜像
   或优先级 1 备份，哈希核对后再刷。
2. 切回另一槽位启动（若其系统完整）。
3. 官方线刷包整包恢复（本固件 tgz 已在本机留存并校验 SHA256；
   注意 flash_all_lock 类脚本会重新上锁 BL，禁止使用带 lock 的变体；
   本项目不运行固件内脚本，刷写命令由用户确认后逐条执行）。
4. EDL/9008 为最后手段（需授权文件/账号条件，未验证，不作为计划内路径）。

## 4. 首次刷写演练要求

- 第一次只刷“原厂 boot.img 原样刷回同槽位”，验证备份/刷写/启动闭环，
  成功后再刷任何自制镜像。
- 每次刷写记录：镜像 SHA256、目标分区、槽位、命令、结果、启动日志。
- 出现无法启动/循环重启/异常发热立即停止并按 §3 恢复。

## 5. 未验证项

- 实机当前槽位与各分区实际内容哈希（未接触实机）。
- persist/EFS 备份工具可用性（fastboot 读分区受 BL 限制的程度未实测）。
- vbmeta AVB 校验在 BL 解锁状态下的实际行为（静态解析见阶段 2 文档，
  未实机验证）。
