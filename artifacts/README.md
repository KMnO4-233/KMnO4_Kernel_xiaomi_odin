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

## 2026-12-26 补入（未验证启动）

| 文件 | 说明 | 大小 (B) |
|---|---|---|
| `kmno4-54-clang11-modules.tar.gz` | 5.4 clang11（原厂工具链）99 个 .ko，见 `docs/stage06-clang11-modules.md` | 40,633,875 |
| `kmno4-54-clang11-modules-manifest.tsv` | 上述 modules 路径/大小/SHA-256/vermagic 清单 | 18,297 |
| `Image-7.3.10-KMnO4-odin-lto-none-UNTESTED` | 7.3.10 odin DTS 扩展版 Image，LTO_NONE，见 `docs/stage07-dts-expansion.md` | 42,052,096 |
| `Image-7.3.10-KMnO4-odin-full-lto-UNTESTED` | 7.3.10 odin DTS 扩展版 Image，Full LTO | 50,334,208 |
| `sm8350-xiaomi-odin.dtb` | 7.3 odin DTS 扩展版 DTB | 82,944 |

以上产物**已编译、未验证启动/加载**，禁止直接 flash；实机测试只能按
刷机指南走 fastboot boot 临时启动并先完成备份、取得明确确认。
