# 阶段 4 报告：BPF B1 实施 + erofs 定案实验（2026-12-26）

边界：CNB 64 核容器编译（配额 -j24），源码锁定 MiCode `scorpio-o-oss`
`a36928ce4998125d9e71d1377a52d68cfe156872` + stage3 补丁。未刷机、未碰实机。
全部产物**已编译未验证启动**，不声称可刷可启动。产物回收
`~/workspace/cnb-artifacts/2026-12-26/` 并校验 sha256。

## 1. B1 完成度

范围（阶梯 B1）：UAPI + hash/array/percpu map + socket_filter/cgroup_skb
prog 骨架 + bpffs pin。补丁 `kernel/patches/stage4/0001-bpf-b1-uapi-maps-prog-bpffs.patch`
（2401 行，含 stage3 verifier 骨架修复前置；gcc-wrapper 宿主补丁仍在 stage3）。

已实施：

- UAPI 编号对齐 Linux 5.10：`bpf_cmd`（至 BPF_PROG_BIND_MAP）、
  `bpf_map_type`（至 INODE_STORAGE，含 RINGBUF=27）、`bpf_prog_type`
  （至 SK_LOOKUP）、`bpf_attach_type`、`bpf_func_id`（156 个 helper id，
  ringbuf_output=130）。未实现命令/类型明确返回 -EINVAL/-EOPNOTSUPP，
  不做静默别名。`union bpf_attr` 扩到 map_create/elem/prog_load/obj/attach
  的 5.10 布局（含 map_name/prog_name/expected_attach_type/flags）；
  BTF/func_info/line_info/inner_map 等非零字段返回 -EOPNOTSUPP（B5）。
- map：HASH、PERCPU_HASH、ARRAY、PERCPU_ARRAY 自研简版实现
  （`kernel/bpf/hashtab.c`、`arraymap.c`），语义含
  BPF_ANY/NOEXIST/EXIST、max_entries 上界（-E2BIG）、get_next_key、
  percpu 用户态多槽拷贝（nr_cpu_ids × round_up(value,8)）、
  程序侧 this-CPU 槽。不是上游 hashtab 的 prealloc/LRU/lockless 版，
  B2 换 verifier 时可替换。
- prog：SOCKET_FILTER 与 CGROUP_SKB 注册（`net/core/filter.c`），
  ctx 为 `struct sk_buff` 直达（3.18 verifier 无 __sk_buff 重写），
  `is_valid_access` 白名单 len/data_len/mac_len/hdr_len/queue_mapping/
  tc_index/skb_iif/hash/vlan_tci/protocol 只读 + priority/mark 读写。
  **限制**：按现代 __sk_buff 偏移编译的程序尚不能通过验证，B2 处理。
- helper（12 个有原型，其余 verifier 拒绝）：map_lookup/update/delete_elem、
  ktime_get_ns、get_prandom_u32、get_smp_processor_id、
  get_current_pid_tgid、get_current_uid_gid、get_current_comm、
  skb_load_bytes、get_socket_uid、jiffies64。verifier 新增
  ARG_PTR_TO_CTX 参数类型。
- bpffs：`kernel/bpf/inode.c`，文件系统名 `bpf`、magic 0xcafe4a11，
  BPF_OBJ_PIN/BPF_OBJ_GET、mkdir 子目录、unlink 释放引用。
  无 xattr/uid/gid mount 选项。
- socket_filter 挂载：新增 SO_ATTACH_BPF(50) + `sk_attach_bpf()`，
  eBPF prog 释放走 refcount/used_maps 路径（与 classic filter 区分）。
  cgroup_skb 仅 load/pin，BPF_PROG_ATTACH 仍 -EOPNOTSUPP（B3）。

编译验证（CNB，`gemini_user_defconfig` + BPF_SYSCALL/BPF_JIT，-j24，exit=0）：

| 产物 | 大小 | SHA256 |
|---|---|---|
| Image.gz-dtb（B1） | 22,163,916 B | `f0cf720bed550370a71b92a68d6a2de5c583b36d43100ba38901ce6c58695aaa` |
| Image（B1） | — | `32950f538bb102456722bb4cea4a30ada81e780bfea03a210e12ee2eacbda364` |

对照 stage3 骨架版 22,161,307 B。vmlinux 符号核对：htab/array 注册、
bpf_obj_pin、sk_attach_bpf、bpf_base_func_proto、bpffs init 均在。
功能未验证（无实机/无 QEMU 冒烟），load/pin/attach 仅编译级证据。

## 2. erofs 定案：回移 GO（编译级），转 ext4 降为兜底

选源：Linux v5.4 `fs/erofs`（stable 219d5433，6613 行含头文件）。
理由：erofs 首个上游版本、pre-iomap（readpage/readpages 与 3.18 VFS
同构）、且恰支持 nezha 实测的 feature_incompat=0x1（LZ4_0PADDING）。

实验：原样落入 3.18 树（+fs/Kconfig、fs/Makefile 挂钩、trace 头），
开 EROFS_FS/XATTR/POSIX_ACL/SECURITY/ZIP 编 `fs/erofs/`：

- 首轮 51 个 error，去重约 25 类：atomic_cond_read_relaxed、VAL、
  blk_status_t/bi_status/bvec_iter_all、iterate_shared、i_link、
  statx attributes、SB_*、EROFS_SUPER_MAGIC_V1、build_bug.h、
  LZ4_decompress_safe_partial、clear_and_wake_up_bit、lru_to_page、
  page_ref_count、inode_nohighmem、fs_ftype_to_dtype、
  d_really_is_negative、FT_DIR 等。
- 垫片迭代 4 轮后 `fs/erofs/` 编译通过，全量 Image.gz-dtb 链接通过。
  相对 5.4 原版的 shim diff 仅 251 行（9 个文件），补丁归档
  `kernel/patches/stage4/0002-erofs-5.4-backport-to-3.18.patch`（6928 行，
  含 fs/erofs 全源码 + trace 头 + Kconfig/Makefile 挂钩）。
  配置片段 `kernel/patches/stage4/b1-erofs.config`
  （CLUSTER_PAGE_LIMIT=16，防 nezha cluster 大于 1 页时拒挂；确切值
  须在挂载实验前从镜像超级块核对）。

| 产物 | 大小 | SHA256 |
|---|---|---|
| Image.gz-dtb（B1+erofs） | 22,187,973 B | `e70f738c8af9871960bf8b96d448bbf4e7a583736e0ced3775c0a3839c3927b6` |

判定证据与风险：

- 回移成本实测低：251 行垫片 + 已有 LZ4 本体（3.18 lib/lz4 在位，
  仅缺 partial 接口，垫片用已知输出长度的 lz4_decompress 等价替代，
  前提 target==capacity，erofs 调用点满足）。分区预算因此不必为
  erofs 转 ext4 膨胀体积，super 放 userdata 方案的 erofs 前置解除
  （编译级）。
- 运行时风险未验证：iterate（非 iterate_shared）锁语义、bio endio
  旧签名、xa tagged-pointer 改 bit1 + 自加 workstn_lock（并修正
  5.4 原版解引用 tagged pointer 的 register 路径）、xattr handler
  旧签名适配、fast symlink follow_link、shrinker/workgroup 并发。
  任一处语义偏差都可能挂载失败或数据损坏，须 QEMU/实机挂载
  nezha 镜像只读校验（文件清单/哈希对 dump.erofs 结果）后才算定案
  落地。
- 转 ext4 仍保留为兜底：若挂载实验失败，离线解包转 ext4 路线
  不受影响（userdata 空间充足）。

## 3. 阻塞与下一步

- 无编译阻塞。未验证：一切启动/挂载/程序加载行为。
- 下一步建议：B2 verifier/JIT 换代（含 __sk_buff ctx 重写）；
  并行做 erofs 挂载冒烟（QEMU 或实机只读挂 nezha system 镜像校验）。
- 刷写相关动作仍走备份清单 + Vargas 确认门。
