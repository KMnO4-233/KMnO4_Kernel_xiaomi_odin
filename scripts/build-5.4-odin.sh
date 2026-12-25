#!/bin/bash
# KMnO4-Kernel stage 3: 5.4 QGKI fallback-track build (comparison).
# Uses the stage 2 generated odin QGKI .config and the AOSP
# clang-r416183 prebuilt named by the vendor build.config.common.
# Builds Image only first (modules are a follow-up if Image succeeds).
# Does not flash anything.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/build/odin-5.4-isolated-src"
OUT="$ROOT/build/odin-5.4-qgki"
CLANG_BIN="$ROOT/build/toolchains/clang-r416183/bin"
JOBS="${JOBS:-4}"

export PATH="$CLANG_BIN:$ROOT/build/host-tools/root/usr/bin:$PATH"
export BISON_PKGDATADIR="$ROOT/build/host-tools/root/usr/share/bison"
export M4="$ROOT/build/host-tools/root/usr/bin/m4"

mkdir -p "$OUT"
if [ ! -f "$OUT/.config" ]; then
	cp "$ROOT/build/odin-5.4-defconfig/.config" "$OUT/.config"
fi

echo "== toolchain =="
clang --version | head -2
ld.lld --version | head -1
echo "== config summary =="
grep -E '^CONFIG_(LOCALVERSION|QGKI|ARCH_LAHAINA|LTO_CLANG|CFI_CLANG|SHADOW_CALL_STACK)=' \
	"$OUT/.config" || true

echo "== olddefconfig (non-interactive) =="
make -C "$SRC" ARCH=arm64 O="$OUT" \
	CC=clang LD=ld.lld CLANG_TRIPLE=aarch64-linux-gnu- \
	CROSS_COMPILE=aarch64-linux-gnu- LLVM_IAS=1 \
	HOSTCC=gcc HOSTCXX=g++ olddefconfig < /dev/null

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
