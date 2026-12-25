#!/bin/bash
# KMnO4-Kernel stage 5b: 5.4 nobakasu rebuild with the stock toolchain
# clang-r383902b1 (clang 11.0.2, Android build 6877366 -- the exact
# compiler string in the stock kernel), isolating the toolchain variable
# vs the stage 3 clang-r416183 (12.0.4) nobakasu Image.
# Source: build/odin-5.4-pristine-src (copy of kernel/device/
# xiaomi-odin-5.4 @ f8240609 without .git, NO BakaSU hooks -- the
# stage 4 isolated-src contains KernelSU + manual hooks and must not
# be used for a nobakasu build). Config: stage 2 odin QGKI .config,
# same starting point as stage 3; olddefconfig resolves toolchain-
# dependent symbols. Independent output dir; does not overwrite the
# stage 3/4 products. Does not flash anything.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/build/odin-5.4-pristine-src"
OUT="$ROOT/build/odin-5.4-qgki-clang11"
CLANG_BIN="$ROOT/build/toolchains/clang-r383902b1/bin"
JOBS="${JOBS:-4}"

export PATH="$CLANG_BIN:$ROOT/build/host-tools/root/usr/bin:$PATH"
export BISON_PKGDATADIR="$ROOT/build/host-tools/root/usr/share/bison"
export M4="$ROOT/build/host-tools/root/usr/bin/m4"

# nobakasu guard: no BakaSU hooks / KernelSU in source
if grep -q ksu_handle "$SRC/fs/exec.c" "$SRC/fs/stat.c" "$SRC/fs/open.c" \
		"$SRC/kernel/reboot.c" || [ -e "$SRC/KernelSU" ]; then
	echo "ERROR: source contains BakaSU hooks, refusing nobakasu build" >&2
	exit 1
fi
echo "nobakasu guard: source clean (no ksu_handle, no KernelSU/)"

mkdir -p "$OUT"
if [ ! -f "$OUT/.config" ]; then
	cp "$ROOT/build/odin-5.4-defconfig/.config" "$OUT/.config"
fi

echo "== toolchain =="
clang --version | head -2
ld.lld --version | head -1
echo "== config summary (pre-olddefconfig) =="
grep -E '^CONFIG_(LOCALVERSION|QGKI|ARCH_LAHAINA|LTO_CLANG|CFI_CLANG|SHADOW_CALL_STACK)=' \
	"$OUT/.config" || true

echo "== olddefconfig (non-interactive) =="
make -C "$SRC" ARCH=arm64 O="$OUT" \
	CC=clang LD=ld.lld CLANG_TRIPLE=aarch64-linux-gnu- \
	CROSS_COMPILE=aarch64-linux-gnu- LLVM_IAS=1 \
	HOSTCC=gcc HOSTCXX=g++ olddefconfig < /dev/null || exit $?
echo "== config summary (post-olddefconfig) =="
grep -E '^CONFIG_(CC_VERSION_TEXT|CLANG_VERSION|LOCALVERSION|QGKI|LTO_CLANG|CFI_CLANG|SHADOW_CALL_STACK|RELR|INIT_STACK_ALL_ZERO|KSU)=' \
	"$OUT/.config" || true
grep -c '^CONFIG_.*=y' "$OUT/.config" || true

echo "== build Image (jobs=$JOBS) =="
time make -C "$SRC" ARCH=arm64 O="$OUT" -j"$JOBS" \
	CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm \
	OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip \
	CLANG_TRIPLE=aarch64-linux-gnu- CROSS_COMPILE=aarch64-linux-gnu- \
	LLVM_IAS=1 HOSTCC=gcc HOSTCXX=g++ \
	Image < /dev/null
rc=$?
echo "MAKE_EXIT:$rc"
if [ $rc -eq 0 ]; then
	ls -l "$OUT/arch/arm64/boot/Image"
	sha256sum "$OUT/arch/arm64/boot/Image"
	strings "$OUT/arch/arm64/boot/Image" | grep -m1 "Linux version" || true
fi
exit $rc
