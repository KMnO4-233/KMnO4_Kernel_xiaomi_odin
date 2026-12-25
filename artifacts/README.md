# artifacts — 已回收 CNB 编译产物（未验证启动）

2026-12-25 从腾讯 CNB 临时编译主机回收，SHA-256 见 `SHA256SUMS.txt`
（回收时本地校验通过）。

| 文件 | 说明 | 大小 (B) |
|---|---|---|
| `kmno4-Image-7.3.10-cnb` | Linux 7.3.10 odin Image，LTO_NONE | 42,052,096 |
| `kmno4-Image-7.3.10-fulllto-cnb` | Linux 7.3.10 odin Image，Full LTO | 50,199,040 |
| `kmno4-odin-7.3.10-cnb.dtb` | odin DTB | 69,737 |
| `kmno4-Image-5.4-clang11-bakasu-cnb` | 5.4.86-qgki clang11+BakaSU Image，2026-12-26 CNB 编译 | 38,728,192 |

**未验证启动**：以上 Image/DTB 仅编译成功，未打包为 boot.img 验证、
未在实机启动。禁止直接 flash；如需实机测试，只能按
`docs/flashing-guide-v1.md` 与 stage05 诊断结论走 fastboot boot
临时启动并先完成备份。

5.4 轨 clang11+BakaSU Image 已于 2026-12-26 回收补入，大小与本地对照 Image 一致。
