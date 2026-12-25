# 交接包：阶段 4（保底轨可打包里程碑 + 研究轨证据表）— Muse

## 1. 项目 / 阶段 / 负责人 / 日期

KMnO4-Kernel（Xiaomi MIX 4 odin，SM8350-AC，Linux 7.3 研究）；
阶段 4；负责人 Muse；2026-12-23。
用户已给项目范围内完全权限，并明确要求打包第一版 img 做实机测试，
顺序先 5.4 后 7.3.10。刷写由用户执行，本阶段未刷机、未接触实机、
未运行固件内脚本/二进制。实机有 root、有电脑 adb/fastboot 环境。

## 2. 本阶段目标与实际完成情况

目标：保底轨可打包里程碑 + 研究轨证据表。实际全部完成：
- 5.4 QGKI modules 编译成功（99 个 .ko，7m41s），与原厂
  vendor_boot 46 个 .ko 逐项对照完成（scripts/compare_modules.py）。
- BakaSU Manual Hook 集成原型编译成功（Image 38,597,120 B）。
- 两个 boot.img 打包完成并通过结构检查，产物在 release/：
  5.4 BakaSU 版与 7.3.10 实验版（experimental-untested）。
- odin DTS 外设证据表 35 项完成（docs/odin-peripheral-evidence.md）。
- 实机测试指南 docs/flashing-guide-v1.md 完成（含 root 终端
  备份方案、fastboot boot 优先、恢复步骤、回传清单）。
细节见 docs/stage04-packaging.md。**两镜像均未验证启动。**

## 3. 修改/新增文件清单（入 git）

- `configs/odin-5.4-bakasu.fragment`：BakaSU 配置 fragment。
- `patches/0002-bakasu-drivers-link.patch`、
  `patches/0003-bakasu-manual-hooks.patch`：集成补丁（可审计）。
- `scripts/pack_bootimg.py`、`scripts/compare_modules.py`。
- `checksums/stage04.sha256`（103 行：两 Image、两 boot.img、99 .ko）。
- `docs/stage04-packaging.md`、`docs/flashing-guide-v1.md`、
  `docs/odin-peripheral-evidence.md`、PROJECT_STATUS/DECISIONS 更新、
  本交接包。
不入 git：release/*.img（交付产物，192 MiB×2）、build/ 全部
（含隔离副本内 KernelSU/ 完整副本与 drivers/kernelsu 符号链接、
无 BakaSU 版 Image 备份）、logs/stage04-*.log 与
logs/stage04-bakasu-hooks.md（钩子清单研究，结论已摘要入 stage04 文档）。

## 4. Git 信息

阶段 3 commit 4dc80e0。阶段 4 提交见仓库 git log（接手者实测）。
无远程仓库。作者 Muse / Muse@local。基线不变：
7.3.10 ea5adf2e、odin 5.4 f8240609、BakaSU ed005f8d、
devicetree c140e6d3、wlan 21ca0078、clang-r416183。

## 5. 执行命令与关键输出（摘要）

- modules：阶段 3 工具链/配置增量 `make … modules`，EXIT:0。
  对照结论：原厂一阶段 45 个模块（更正阶段 2 的 40）在 QGKI
  配置中为 =y 内建、vermagic 无 -qgki 属 boot-gki 模块集；
  msm_drm 自编译 strip 后 4,233,576 B vs 原厂 4,281,616 B。
- BakaSU：隔离副本内 KernelSU/ 完整副本（浅克隆已 unshallow，
  HEAD=ed005f8d 干净）+ 符号链接 + 补丁 0002/0003 + fragment
  合并 olddefconfig 校验（MANUAL_HOOK=y，Tracepoint/SUSFS 未选）。
  首编标签后声明报错，修复后二编 EXIT:0（7m32s，LTO/CFI/SCS 未关），
  Image 38,597,120 B sha256 2cd76580…，版本串 5.4.86-qgki。
- 打包：`scripts/pack_bootimg.py --kernel <Image> --stock-boot
  vendor/odin-android11/extracted/boot.img --out release/<name>.img`
  两次；parse_bootimg.py 回读 + 字节核对：header v3、ramdisk 与
  原厂逐字节一致、kernel 与 Image 一致、192 MiB 分区容量内。
  5.4 版 sha256 c07f833f…，7.3.10 实验版 sha256 a4d24764…。
- 实机回传核对：槽位 _a、dtbo_idx=39、dtb_idx=0=Lahaina V2.1
  （GPU 顶档 840 MHz）、cpu7 2,995,200 kHz、面板 k8_42_02_0a_dsc、
  pstore 空且 dmesg 无 ramoops（分析见 flashing-guide §5）。

## 6. 编译/测试结果

modules 成功；BakaSU Image 成功；两 boot.img 结构检查通过。
实机测试未执行（等用户按指南执行并回传）；启动未验证。

## 7. 已确认技术结论

1. 一阶段模块集属 boot-gki 内核，与 QGKI 内核并存是出厂形态；
   自编译 QGKI 内核内建同批驱动，vendor_boot 不重打包（D11）。
2. BakaSU Manual Hook 在 odin 5.4 树上 8 调用点全部匹配、
   可编译；运行时与管理器兼容性未验证。
3. 实机选板正确：dtb_idx=0 Lahaina V2.1、888 Plus 3.0 GHz 确认。
4. 上游 7.3.10 sm8350 支持完整度高于阶段 1 记录（证据表 §5）；
   外设难度低12/中9/高8/极高6。

## 8. 未完成 / 已知问题 / 风险

- 两镜像启动、BakaSU 运行时、AVB 对自制 boot 的实际行为未验证。
- pstore 为空原因未定论（日志覆盖/记录被消费/注册失败三选一，
  指南 §1/§5 有只读核查命令）。
- 自编译 Image 与原厂大小差（约 8.9 MB）仍未解释。
- 7.3 DTS 骨架未按证据表补 PMIC include 与低难度外设节点。
- 刷写前置：flashing-guide §1 备份（_a 槽位）+ 用户执行；
  首次只 fastboot boot 临时启动，7.3 版禁止 flash。

## 9. 不应随意修改的文件/接口

- `docs/开发任务书_v1.3.txt` 只读（含签名 URL，绝不抄入 git）。
- patches/0001–0003、configs/*.fragment 为阶段基线，
  修改须同步文档与哈希；release/ 产物与 checksums/stage04.sha256
  对应，重打包须更新哈希并通知用户（已交付文件勿静默替换）。
- .gitignore 大文件排除不得放宽到固件/克隆/镜像/工具链。

## 10. 下一阶段唯一任务范围（阶段 5 建议）

先等用户实机回传（5.4 临时启动结果为第一优先级证据），据回传
分流：(a) 5.4 成功进系统：核对 BakaSU 管理器兼容、dmesg 一阶段
模块加载行为、pstore 状态，决定是否 flash 长期使用；
(b) 5.4 失败：按回传日志定位（打包/AVB/内核差异），必要时用
无 BakaSU 版 Image 对照打包管线；(c) 7.3 实验版结果决定
ramoops 布局是否跨重启有效。
并行研究轨小步：按证据表给 7.3 DTS 骨架补 PMIC include 与
低难度外设节点（显示/GPU/UFS/USB 等），编译验证。
验收：回传证据入 docs/、结论更新 PROJECT_STATUS；
刷写仍由用户执行并单独确认。

## 11. 外部来源清单

- BakaSU 官方 manual-integrate 页面（只读抓取，未执行命令），
  与锁定 commit ed005f8d 交叉核对。
- 其余基线来源见 source-baseline.md 与阶段 1–3 交接包。
