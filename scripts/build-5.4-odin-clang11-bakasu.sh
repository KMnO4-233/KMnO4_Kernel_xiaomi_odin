#!/bin/bash
# KMnO4-Kernel stage 5c: 5.4 BakaSU rebuild with the stock toolchain
# clang-r383902b1 (clang 11.0.2, Android build 6877366), prebuilt for
# the branch "nobakasu clang12 black, nobakasu clang11 boots" so the
# next step (bakasu on the proven toolchain) needs no compile wait.
# Source: build/odin-5.4-isolated-src (stage 4 BakaSU manual-hook
# integration: hooks in fs/exec.c, fs/stat.c, fs/open.c,
# kernel/reboot.c, drivers/kernelsu -> ../KernelSU/kernel).
# Config: stage 4 bakasu .config (build/odin-5.4-qgki/.config,
# CONFIG_KSU=y) as starting point; olddefconfig resolves toolchain-
# dependent symbols. Independent output dir; does not overwrite the
# stage 3/4/5b products. LTO_CLANG/CFI_CLANG/SHADOW_CALL_STACK kept.
# Does not flash anything; product is untested, fastboot boot only.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/build/odin-5.4-isolated-src"
OUT="$ROOT/build/odin-5.4-qgki-clang11-bakasu"
CLANG_BIN="$ROOT/build/toolchains/clang-r383902b1/bin"
JOBS="${JOBS:-4}"

export PATH="$CLANG_BIN:$ROOT/build/host-tools/root/usr/bin:$PATH"
export BISON_PKGDATADIR="$ROOT/build/host-tools/root/usr/share/bison"
export M4="$ROOT/build/host-tools/root/usr/bin/m4"

# bakasu guard: manual hooks present in all four files + kernelsu link
for f in fs/exec.c fs/stat.c fs/open.c kernel/reboot.c; do
	if ! grep -q ksu_handle "$SRC/$f"; then
		echo "ERROR: ksu_handle hook missing in $f, refusing bakasu build" >&2
		exit 1
	fi
done
if [ ! -L "$SRC/drivers/kernelsu" ]; then
	echo "ERROR: drivers/kernelsu symlink missing, refusing bakasu build" >&2
	exit 1
fi
echo "bakasu guard: hooks present (exec/stat/open/reboot), drivers/kernelsu -> $(readlink "$SRC/drivers/kernelsu")"

# toolchain guard: exact stock compiler string
VER="$(clang --version | head -1)"
echo "toolchain: $VER"
case "$VER" in
*"Android (6877366 based on r383902b1) clang version 11.0.2"*) ;;
*)
	echo "ERROR: unexpected clang version string, refusing build" >&2
	exit 1
	;;
esac
ld.lld --version | head -1

mkdir -p "$OUT"
if [ ! -f "$OUT/.config" ]; then
	cp "$ROOT/build/odin-5.4-qgki/.config" "$OUT/.config"
fi
# config guard (pre-olddefconfig): stage 4 bakasu config must carry KSU
if ! grep -q '^CONFIG_KSU=y' "$OUT/.config"; then
	echo "ERROR: CONFIG_KSU=y missing in starting .config" >&2
	exit 1
fi
echo "== config summary (pre-olddefconfig) =="
grep -E '^CONFIG_(LOCALVERSION|QGKI|ARCH_LAHAINA|LTO_CLANG|CFI_CLANG|SHADOW_CALL_STACK|KSU|KSU_MANUAL_HOOK)=' \
	"$OUT/.config" || true

echo "== olddefconfig (non-interactive) =="
make -C "$SRC" ARCH=arm64 O="$OUT" \
	CC=clang LD=ld.lld CLANG_TRIPLE=aarch64-linux-gnu- \
	CROSS_COMPILE=aarch64-linux-gnu- LLVM_IAS=1 \
	HOSTCC=gcc HOSTCXX=g++ olddefconfig < /dev/null || exit $?
echo "== config summary (post-olddefconfig) =="
grep -E '^CONFIG_(CC_VERSION_TEXT|CLANG_VERSION|LOCALVERSION|QGKI|LTO_CLANG|CFI_CLANG|SHADOW_CALL_STACK|RELR|INIT_STACK_ALL_ZERO|INIT_STACK_NONE|KSU|KSU_MANUAL_HOOK)=' \
	"$OUT/.config" || true
grep -c '^CONFIG_.*=y' "$OUT/.config" || true
# config guard (post-olddefconfig): KSU + hardening must survive
for sym in CONFIG_KSU CONFIG_LTO_CLANG CONFIG_CFI_CLANG CONFIG_SHADOW_CALL_STACK; do
	if ! grep -q "^$sym=y" "$OUT/.config"; then
		echo "ERROR: $sym=y lost after olddefconfig, refusing build" >&2
		exit 1
	fi
done
echo "config guard: KSU/LTO_CLANG/CFI_CLANG/SHADOW_CALL_STACK all =y"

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
	strings "$OUT/arch/arm64/boot/Image" | grep -c ksu_handle || true
fi
exit $rc
