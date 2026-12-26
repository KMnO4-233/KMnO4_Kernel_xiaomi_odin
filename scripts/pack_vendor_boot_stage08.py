#!/usr/bin/env python3
"""Stage 8A: pack experimental vendor_boot / dtbo variants for odin (MIX 4).

Local only, never flashes, never executes firmware content (stock images are
parsed read-only). All outputs are UNTESTED on device.

vendor_boot header v3 layout (stock, verified 2026-12-26):
  magic VNDRBOOT, header_version=3, page_size=4096, kernel_addr=0x8000,
  ramdisk_addr=0x1000000, vendor_ramdisk_size, cmdline[2048],
  tags_addr=0x100, name[16], header_size=2112, dtb_size, dtb_addr=0x1f00000.
  Body: header page | vendor ramdisk (page aligned) | dtb (page aligned).

Variants:
  A nomodules : our odin DTB + vendor ramdisk with all .ko removed
                (dirs + fstab kept, modules.load/dep/alias/softdep emptied)
  B stockrd   : our odin DTB + stock vendor ramdisk byte-identical
  each as trimmed / trimmed+AVB-footer(EOF); A also as 96MiB stock-isomorphic
  (AVB blob at content end, footer at partition end, like stock).
dtbo variants: stock 58 entries with entry[39] (odin overlay) replaced by a
  minimal empty overlay (root props copied, no fragments/fixups), as
  trimmed / trimmed+AVB-footer(EOF) / 16MiB stock-file-size-isomorphic.

AVB blob mirrors stock vendor_boot/dtbo: 640 B (256 B header + 384 B aux),
algorithm NONE, one sha256 hash descriptor, no fingerprint property (honest
labelling). Salt is deterministic (sha256 of a fixed label) so rebuilds are
byte-identical; stock avbtool uses a random salt.
"""
import argparse, gzip, hashlib, os, struct, sys

ROOT = os.path.expanduser("~/workspace/KMnO4-Kernel")
STOCK_VB = f"{ROOT}/vendor/odin-android11/extracted/vendor_boot.img"
STOCK_DTBO = f"{ROOT}/vendor/odin-android11/extracted/dtbo.img"
OUR_DTB = os.path.expanduser(
    "~/workspace/cnb-artifacts/2026-12-26/kmno4-7.3-dts/sm8350-xiaomi-odin.dtb")
OUTDIR = f"{ROOT}/release"
PAGE = 4096
VB_PART = 96 * 1024 * 1024
DTBO_STOCK_FILE = 16 * 1024 * 1024
DTBO_PART = 24 * 1024 * 1024
# Stock cmdline already contains console=ttyMSM0,115200n8 and
# androidboot.hardware=qcom; keep it verbatim and append debug/pstore items.
# ramoops_memreserve is a 5.4 downstream hack and is NOT added: 7.3 uses the
# DT /reserved-memory/ramoops@b0000000 node. ramoops.dump_oops=1 is a real
# upstream module param (fs/pstore/ram.c) and only makes the DT default
# (max_reason=KMSG_DUMP_OOPS) explicit.
CMDLINE_APPEND = " earlycon=qcom_geni,0x0098c000 loglevel=8 ramoops.dump_oops=1"


def align(x, a=PAGE):
    return (x + a - 1) // a * a


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ---------- AVB ----------
def avb_blob(image, partition_name):
    salt = hashlib.sha256(f"KMnO4-stage08-{partition_name}".encode()).digest()
    digest = hashlib.sha256(salt + image).digest()
    name = partition_name.encode()
    body = struct.pack(">Q", len(image)) + b"sha256" + b"\x00" * 26
    body += struct.pack(">IIII", len(name), len(salt), len(digest), 0)
    body += b"\x00" * 60 + name + salt + digest
    desc = struct.pack(">QQ", 2, len(body)) + body
    desc_padded = desc + b"\x00" * ((8 - len(desc) % 8) % 8)
    aux = desc_padded + b"\x00" * (384 - len(desc_padded))
    hdr = bytearray(256)
    hdr[0:4] = b"AVB0"
    struct.pack_into(">I", hdr, 4, 1)                 # libavb major
    struct.pack_into(">QQ", hdr, 12, 0, len(aux))     # auth=0, aux=384
    struct.pack_into(">I", hdr, 28, 0)                # algorithm NONE
    struct.pack_into(">QQ", hdr, 96, 0, len(desc_padded))
    hdr[128:128 + 13] = b"KMnO4-stage08"
    return bytes(hdr) + aux  # 640 B, same size as stock vendor_boot/dtbo blob


def avb_footer(orig_size, vbmeta_offset, vbmeta_size):
    foot = struct.pack(">4sIIQQQ", b"AVBf", 1, 0,
                       orig_size, vbmeta_offset, vbmeta_size)
    return foot + b"\x00" * (64 - len(foot))


def with_footer(content, partition_name, pad_to=None):
    """content = original_image (already page-aligned end for vendor_boot;
    for dtbo content end is dtbo total_size, blob starts at align(content)
    like stock dtbo: orig=15156808, vbmeta_offset=15159296)."""
    blob_off = align(len(content)) if partition_name == "dtbo" else len(content)
    blob = avb_blob(content, partition_name)
    footer = avb_footer(len(content), blob_off, len(blob))
    out = content + b"\x00" * (blob_off - len(content)) + blob
    if pad_to:
        assert len(out) + 64 <= pad_to
        out += b"\x00" * (pad_to - 64 - len(out)) + footer
    else:
        out += footer
    return out


# ---------- cpio (newc) ----------
def parse_cpio(data):
    entries, pos = [], 0
    while pos + 110 <= len(data):
        assert data[pos:pos + 6] in (b"070701", b"070702")
        f = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        namesize, filesize = f[11], f[6]
        name = data[pos + 110:pos + 110 + namesize - 1].decode()
        body_off = pos + align(110 + namesize, 4)
        entries.append((name, f, data[body_off:body_off + filesize]))
        if name == "TRAILER!!!":
            break
        pos = body_off + align(filesize, 4)
    return entries


def build_cpio(entries):
    out = bytearray()
    for name, f, body in entries:
        namesize = len(name) + 1
        fields = list(f)
        fields[6] = len(body)
        fields[11] = namesize
        fields[12] = 0
        hdr = b"070701" + b"".join(b"%08x" % v for v in fields)
        out += hdr + name.encode() + b"\x00"
        out += b"\x00" * (align(110 + namesize, 4) - 110 - namesize)
        out += body + b"\x00" * (align(len(body), 4) - len(body))
    out += b"\x00" * (align(len(out), 512) - len(out))  # stock pads to 512
    return bytes(out)


def nomodules_ramdisk(stock_gz):
    entries = parse_cpio(gzip.decompress(stock_gz))
    kept, dropped = [], []
    for name, f, body in entries:
        if name.endswith(".ko"):
            dropped.append(name)
            continue
        if os.path.basename(name) in ("modules.load", "modules.dep",
                                      "modules.alias", "modules.softdep"):
            body = b""  # present but empty: explicit "load nothing"
        kept.append((name, f, body))
    cpio = build_cpio(kept)
    # deterministic gzip: mtime=0, OS=3 (unix) like stock header 1f8b0800...0003
    gz = gzip.compress(cpio, compresslevel=9, mtime=0)
    gz = gz[:9] + b"\x03" + gz[10:]
    return gz, kept, dropped


# ---------- vendor_boot ----------
def pack_vendor_boot(stock, ramdisk_gz, dtb, cmdline):
    hv, page, kaddr, raddr, _ = struct.unpack_from("<5I", stock, 8)
    tags = struct.unpack_from("<I", stock, 2076)[0]
    hsize = struct.unpack_from("<I", stock, 2096)[0]
    daddr = struct.unpack_from("<Q", stock, 2104)[0]
    assert (hv, page, hsize) == (3, PAGE, 2112)
    assert len(cmdline) < 2048
    header = bytearray(PAGE)
    header[0:8] = b"VNDRBOOT"
    struct.pack_into("<5I", header, 8, hv, page, kaddr, raddr, len(ramdisk_gz))
    header[28:28 + len(cmdline)] = cmdline.encode()
    struct.pack_into("<I", header, 2076, tags)
    # name[16] at 2080 stays zero, as stock
    struct.pack_into("<II", header, 2096, hsize, len(dtb))
    struct.pack_into("<Q", header, 2104, daddr)
    body = bytes(header)
    body += ramdisk_gz + b"\x00" * (align(len(ramdisk_gz)) - len(ramdisk_gz))
    body += dtb + b"\x00" * (align(len(dtb)) - len(dtb))
    return body


# ---------- minimal empty-overlay FDT ----------
def build_empty_overlay():
    # root props copied from stock dtbo[39] root; no fragment/__fixups__.
    props = [
        ("model", b"Odin based on Qualcomm Technologies, Inc SM8350\x00"),
        ("compatible", b"qcom,lahaina-mtp\x00qcom,lahaina\x00qcom,mtp\x00"),
        ("qcom,board-id", struct.pack(">II", 0x10008, 0)),
        ("xiaomi,board-id", struct.pack(">II", 7, 0)),
    ]
    strings = b""
    offsets = {}
    for k, _ in props:
        offsets[k] = len(strings)
        strings += k.encode() + b"\x00"
    struct_block = struct.pack(">I", 1) + b"\x00\x00\x00\x00"  # BEGIN_NODE ""
    for k, v in props:
        struct_block += struct.pack(">III", 3, len(v), offsets[k]) + v
        struct_block += b"\x00" * (align(len(v), 4) - len(v))
    struct_block += struct.pack(">II", 2, 9)  # END_NODE, END
    off_rsv, off_struct = 40, 56
    off_strings = off_struct + len(struct_block)
    totalsize = off_strings + len(strings)
    hdr = struct.pack(">10I", 0xD00DFEED, totalsize, off_struct, off_strings,
                      off_rsv, 17, 16, 0, len(strings), len(struct_block))
    return hdr + struct.pack(">QQ", 0, 0) + struct_block + strings


def pack_dtbo_empty39(stock_dtbo):
    magic, total, hsize, esz, count, eoff, page, ver = \
        struct.unpack_from(">8I", stock_dtbo, 0)
    assert magic == 0xD7B7AB1E and count == 58
    entries = []
    for i in range(count):
        dsz, doff, ident, rev = struct.unpack_from(">4I", stock_dtbo, eoff + i * esz)
        custom = struct.unpack_from(">4I", stock_dtbo, eoff + i * esz + 16)
        entries.append([stock_dtbo[doff:doff + dsz], ident, rev, custom])
    empty = build_empty_overlay()
    entries[39][0] = empty
    header_size = eoff + count * esz
    offsets, pos = [], header_size
    for blob, *_ in entries:
        offsets.append(pos)
        pos += len(blob)
    out = bytearray()
    out += struct.pack(">8I", magic, pos, hsize, esz, count, eoff, page, ver)
    for (blob, ident, rev, custom), off in zip(entries, offsets):
        out += struct.pack(">4I", len(blob), off, ident, rev)
        out += struct.pack(">4I", *custom)
    assert len(out) == header_size
    for blob, *_ in entries:
        out += blob
    assert len(out) == pos
    return bytes(out), empty


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dtb", default=OUR_DTB)
    ap.add_argument("--dtb-sha256",
                    default="ebad4717c3e898252ee3ba45a0d44ca83faf7d94a2d21944538e7a84b6f7d1ec")
    ap.add_argument("--tag", default="",
                    help="inserted into output names, e.g. panel")
    args = ap.parse_args()
    tag = f"-{args.tag}" if args.tag else ""
    stock_vb = open(STOCK_VB, "rb").read()
    stock_dtbo = open(STOCK_DTBO, "rb").read()
    dtb = open(os.path.expanduser(args.dtb), "rb").read()
    print(f"our dtb {len(dtb)} sha256={sha(dtb)}")
    assert sha(dtb) == args.dtb_sha256

    rsize = struct.unpack_from("<I", stock_vb, 24)[0]
    stock_rd = stock_vb[PAGE:PAGE + rsize]
    stock_cmdline = stock_vb[28:2076].split(b"\x00")[0].decode()
    cmdline = stock_cmdline + CMDLINE_APPEND
    print(f"stock cmdline ({len(stock_cmdline)}): {stock_cmdline}")
    print(f"new   cmdline ({len(cmdline)}): {cmdline}")

    a_rd, kept, dropped = nomodules_ramdisk(stock_rd)
    print(f"A ramdisk: kept {len(kept)} entries (incl TRAILER), "
          f"dropped {len(dropped)} .ko, gz {len(stock_rd)} -> {len(a_rd)}")
    for name, f, body in kept:
        print(f"  keep {len(body):>6}  {name}")

    os.makedirs(OUTDIR, exist_ok=True)
    products = {}

    def emit(name, data):
        path = f"{OUTDIR}/{name}"
        open(path, "wb").write(data)
        products[name] = data
        print(f"{name}  {len(data)}  sha256={sha(data)}")

    a = pack_vendor_boot(stock_vb, a_rd, dtb, cmdline)
    b = pack_vendor_boot(stock_vb, stock_rd, dtb, cmdline)
    emit(f"vendor_boot-odin-7.3dtb{tag}-nomodules-trimmed-experimental-untested.img", a)
    emit(f"vendor_boot-odin-7.3dtb{tag}-nomodules-trimmed-avbfooter-experimental-untested.img",
         with_footer(a, "vendor_boot"))
    emit(f"vendor_boot-odin-7.3dtb{tag}-nomodules-avbfooter-96MiB-experimental-untested.img",
         with_footer(a, "vendor_boot", pad_to=VB_PART))
    emit(f"vendor_boot-odin-7.3dtb{tag}-stockramdisk-trimmed-experimental-untested.img", b)
    emit(f"vendor_boot-odin-7.3dtb{tag}-stockramdisk-trimmed-avbfooter-experimental-untested.img",
         with_footer(b, "vendor_boot"))

    dtbo, empty = pack_dtbo_empty39(stock_dtbo)
    print(f"empty overlay fdt {len(empty)} sha256={sha(empty)}")
    emit(f"dtbo-odin-emptyoverlay39{tag}-trimmed-experimental-untested.img", dtbo)
    emit(f"dtbo-odin-emptyoverlay39{tag}-trimmed-avbfooter-experimental-untested.img",
         with_footer(dtbo, "dtbo"))
    emit(f"dtbo-odin-emptyoverlay39{tag}-avbfooter-16MiB-experimental-untested.img",
         with_footer(dtbo, "dtbo", pad_to=DTBO_STOCK_FILE))
    return products


if __name__ == "__main__":
    main()
