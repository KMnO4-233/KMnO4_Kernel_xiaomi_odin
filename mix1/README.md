# mix1 — 预留目录（MIX 1 / lithium 澎湃 OS 4 移植轨）

预留给小米 MIX 1（lithium）移植澎湃 OS 4（Android 17）双轨工程的
产物与文档：下游 3.18 内核 + BPF 回移（目标 5.10 水平）编译产物、
阶段审计/盘点文档等。产物回收并校验（SHA-256）后补入，
并在此标注验证状态。

**已补入产物**：`mix1-Image.gz-dtb-cnb`（22,157,663 B，SHA-256 见
`SHA256SUMS.txt`），2026-12-26 CNB 编译的 3.18+BPF 配置
Image.gz-dtb，未验证启动。MIX 1 阶段 0–3 已完成（下游内核首次
全量编译成功、20 个 DTB 与原厂逐字节一致，均未验证启动）。任何后续补入的镜像同样未验证启动、
禁止直接 flash，改 GPT 分区前须先给备份/救砖清单并取得明确确认。

## 阶段 4 补入（2026-12-26，未验证启动）

- `reports/STAGE4-B1-EROFS-2026-12-26.md` — BPF B1 实施 + erofs 回移定案实验报告。
- `kernel/patches/stage4/0001-bpf-b1-uapi-maps-prog-bpffs.patch`、`0002-erofs-5.4-backport-to-3.18.patch`、`b1-erofs.config`。
- `Image.gz-dtb.b1-unverified`（22,163,916 B，SHA-256 `f0cf720b…`）— B1 版。
- `Image.gz-dtb.b1-erofs-unverified`（22,187,973 B，SHA-256 `e70f738c…`）— B1+erofs 版。

以上产物**已编译、未验证启动**，不声称可刷/可启动；禁止直接 flash，
刷写或改 GPT 分区前须先给备份/救砖清单并取得明确确认。
