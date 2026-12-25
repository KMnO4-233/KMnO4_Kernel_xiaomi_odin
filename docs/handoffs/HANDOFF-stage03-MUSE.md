# 交接包：阶段 3（首个可编译里程碑）— Muse

## 1. 项目 / 阶段 / 负责人 / 日期

KMnO4-Kernel（Xiaomi MIX 4 odin，SM8350-AC，Linux 7.3 研究）；
阶段 3；负责人 Muse；2026-12-23。
用户已给项目范围内完全权限（下载/构建/编译/装工具不再逐项请示）；
刷写仍须备份后单独授权。本阶段未刷机、未接触实机、
未运行固件内脚本/二进制。

## 2. 本阶段目标与实际完成情况

目标：两轨至少完成其一的可编译里程碑。实际：**两轨 Image 均成功**。
- A 研究轨：7.3.10 odin DTS 骨架 + configs/odin-7.3.fragment +
  Image（41,785,856 B）+ odin DTB（69,737 B）编译成功。
- B 保底轨：5.4 QGKI Image（38,466,048 B）编译成功，
  AOSP clang-r416183，未关 LTO/CFI/SCS；modules 未单独编译。
细节、哈希、失败插曲见 docs/stage03-build.md；
哈希入 checksums/stage03.sha256。**均未验证启动，不声称可刷。**

## 3. 修改/新增文件清单（入 git）

- `configs/odin-7.3.fragment`：7.3 GKI 风格 fragment（逐项注明理由）。
- `patches/0001-arm64-dts-qcom-add-xiaomi-odin-board-skeleton.patch`：
  上游克隆内 DTS 骨架 + Makefile 注册的可追踪 patch。
- `scripts/build-7.3-odin.sh`、`scripts/build-5.4-odin.sh`：可复现构建脚本。
- `checksums/stage03.sha256`：两轨产物 + 工具链 tarball 哈希。
- `docs/stage03-build.md`、`docs/PROJECT_STATUS.md`（更新）、
  `docs/DECISIONS.md`（新增 D9/D10）、本交接包。
不入 git：build/ 全部产物与工具链（clang-r416183 解包、
host-tools 隔离工具含 bc 与 cpio shim）、logs/stage03-*.log、
上游克隆内未提交 DTS 改动（已导出 patch 存档）。

## 4. Git 信息

阶段 2 commit de3efed。阶段 3 文档提交见仓库 git log（接手者实测）。
无远程仓库。作者 Muse / Muse@local。
基线不变：7.3.10 ea5adf2e、odin 5.4 f8240609、BakaSU ed005f8d、
devicetree c140e6d3、wlan 21ca0078；新增工具链
clang-r416183 @ AOSP prebuilts 7094e5df（SHA256 见 checksums）。

## 5. 执行命令与关键输出（摘要）

- A：`scripts/build-7.3-odin.sh`（defconfig + merge_config fragment +
  olddefconfig + `make ARCH=arm64 LLVM=1 -j4 Image qcom/sm8350-xiaomi-odin.dtb`）。
  首跑缺 llvm 工具致 vdso-offsets.h 为空，修复 PATH 后删除空生成文件
  增量续编；中途运行时重启中断一次，增量续编完成。EXIT:0。
- B：`scripts/build-5.4-odin.sh`（阶段 2 QGKI .config + olddefconfig +
  clang-r416183 全套 LLVM 工具变量 + LLVM_IAS=1，Image）。
  syncconfig 需 stdin </dev/null；缺 cpio 用最小 shim 解决
  IKHEADERS gen_kheaders。ThinLTO 链接 ld.lld RSS 约 2.9 GB 未 OOM。
  MAKE_EXIT:0。
- bc 1.07.1 同 flex/bison/m4 隔离解包补齐（apt-get download + dpkg-deb -x）。

## 6. 编译/测试结果

- A：成功。Image 41,785,856 B
  sha256 a0c7b406fe77b19c539d254e6949a12c0e6cdeb68c5514571cd50743a2e23797；
  DTB 69,737 B sha256 dfe56a05…；版本串 7.3.10-KMnO4-odin-dirty；
  .config =y 3311/=m 1538。
- B：成功。Image 38,466,048 B
  sha256 0ab01bb3a579b9fb2a0172a74f8463ab370331e962eb1239a50958b0d14fcdf7；
  版本串 5.4.86-qgki；原厂对照 47,452,672 B / 5.4.86-qgki-gf9d99a97a122，
  大小差约 9 MB 原因未深究。=y 1903/=m 63。
- 实机测试：未执行。启动验证：未验证。

## 7. 已确认技术结论

1. 7.3.10 + odin DTS 骨架可编译，ramoops DT 节点被 dtc 接受
   （布局仍未实机验证，D8）。
2. fragment 两处与 7.3 Kconfig 的偏差已修正回写
   （CMDLINE_FROM_BOOTLOADER 改名、PSTORE_FTRACE 依赖未满足）。
3. 5.4 QGKI 在本机（4 核/~7.8 GiB）可完整编译含 ThinLTO/CFI/SCS，
   工具链必须是原厂指定 clang-r416183 代际（未试 clang 23 编 5.4）。
4. 本机编译速度：7.3 defconfig 全量约 1 小时级，5.4 约 20 分钟级；
   后续阶段排期按此估算，增量编译优先。

## 8. 未完成 / 已知问题 / 风险

- 7.3 无 odin 外设驱动，DTS 骨架不可启动 Android（预期内）。
- 5.4 modules（63 个 =m）未编译；boot.img 未打包；
  自编译 Image 与原厂大小差未解释。
- BakaSU 未集成（D7：保底轨 Manual Hook，钩子清单未抓取）。
- ramoops 实机布局、DTB base 选择、AVB 行为仍未验证。
- 刷写前置条件不变：docs/backup-recovery.md 清单实机备份 +
  用户单独明确授权 + 首次只刷原厂 boot 演练。

## 9. 不应随意修改的文件/接口

- `docs/开发任务书_v1.3.txt` 只读（含签名 URL，绝不抄入 git）。
- patches/0001 与 configs/odin-7.3.fragment 为阶段 3 基线，
  修改须同步更新 stage03 文档与哈希记录。
- .gitignore 大文件排除不得放宽到固件/克隆/镜像/工具链。

## 10. 下一阶段唯一任务范围（阶段 4 建议）

目标：保底轨可打包里程碑（仍不刷机）。
范围：(1) 5.4 QGKI modules 编译与清单（与 vendor_boot 一阶段
40 个 .ko + msm_drm 对照）；(2) BakaSU Manual Hook 钩子清单抓取
与集成 patch 原型（锁定 commit，不用远程 setup 脚本）；
(3) boot.img 打包：自编译 Image + 原厂 ramdisk，header v3，
结构/大小/哈希检查，产出可复现打包脚本；
(4) 研究轨并行小步：odin DTS 外设节点证据表（stock overlay
逐节点分类：上游已有驱动/需移植/闭源依赖）。
验收：modules 清单与哈希、boot.img 结构检查报告、BakaSU patch
可审计、DTS 证据表入 docs/；未验证启动明确标注。
刷写与实机测试不在阶段 4 范围，须实机备份后另行授权。

## 11. 外部来源清单

- AOSP platform/prebuilts/clang/host/linux-x86 @ 7094e5df
  clang-r416183.tar.gz（官方仓库 archive，SHA256 入 checksums）。
- Ubuntu noble 包 bc 1.07.1（隔离解包，未系统安装）。
- 其余基线来源见 source-baseline.md 与阶段 1/2 交接包。
