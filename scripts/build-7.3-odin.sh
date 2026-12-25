#!/bin/bash
# KMnO4-Kernel stage 3: Linux 7.3.10 odin research-track build.
# Builds arm64 Image + odin DTB from defconfig + configs/odin-7.3.fragment.
# Does not flash anything; output stays under build/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/kernel/upstream/linux-7.3.10"
OUT="$ROOT/build/linux-7.3.10-odin"
FRAG="$ROOT/configs/odin-7.3.fragment"
JOBS="${JOBS:-4}"

# Host tools isolated-extracted in stage 2/3 (flex/bison/m4/bc), no
# system install. See docs/stage03-build.md.
export PATH="$ROOT/build/host-tools/root/usr/bin:/usr/lib/llvm-23/bin:$PATH"
export BISON_PKGDATADIR="$ROOT/build/host-tools/root/usr/share/bison"
export M4="$ROOT/build/host-tools/root/usr/bin/m4"

mkdir -p "$OUT"
echo "== toolchain =="
clang --version | head -1
ld.lld --version | head -1
make --version | head -1
bc --version | head -1
flex --version
bison --version | head -1
echo "== source =="
git -C "$SRC" rev-parse HEAD
git -C "$SRC" status --short

echo "== defconfig + fragment =="
make -C "$SRC" ARCH=arm64 LLVM=1 O="$OUT" defconfig
"$SRC/scripts/kconfig/merge_config.sh" -m -O "$OUT" "$OUT/.config" "$FRAG"
make -C "$SRC" ARCH=arm64 LLVM=1 O="$OUT" olddefconfig

echo "== build Image + odin dtb (jobs=$JOBS) =="
time make -C "$SRC" ARCH=arm64 LLVM=1 O="$OUT" -j"$JOBS" \
	Image qcom/sm8350-xiaomi-odin.dtb

echo "== artifacts =="
ls -l "$OUT/arch/arm64/boot/Image" \
	"$OUT/arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dtb"
sha256sum "$OUT/arch/arm64/boot/Image" \
	"$OUT/arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dtb"
grep -E '^CONFIG_(LOCALVERSION|ARCH_QCOM|PSTORE|PSTORE_RAM|PSTORE_CONSOLE|PSTORE_PMSG|PSTORE_FTRACE|CMDLINE|LTO_NONE)=' \
	"$OUT/.config" || true
