#!/usr/bin/env python3
"""Read-only byte comparison of boot header v3 images + kernel segment anatomy.

Stage 5 diagnosis: stock boot.img vs self-packed images. Only reads bytes;
never executes image content.
Usage: compare_bootimg.py <img> [<img>...]
"""
import hashlib, struct, sys

PAGE = 4096
def align(x, a=PAGE): return (x + a - 1) // a * a

def find_all(data, needle, limit=20):
    out, i = [], 0
    while len(out) < limit:
        j = data.find(needle, i)
        if j < 0: break
        out.append(j); i = j + 1
    return out

def last_nonzero(data):
    i = len(data)
    while i > 0 and data[i-1] == 0: i -= 1
    return i

def kernel_anatomy(k, label):
    print(f"  [{label}] size={len(k)} sha256={hashlib.sha256(k).hexdigest()[:16]}...")
    if len(k) >= 64:
        code0, code1 = struct.unpack_from('<II', k, 0)
        text_off, image_size, flags = struct.unpack_from('<QQQ', k, 8)
        magic = k[56:60]
        pe_off = struct.unpack_from('<I', k, 60)[0]
        print(f"    arm64 hdr: code0={code0:#010x} code1={code1:#010x} text_offset={text_off:#x} "
              f"image_size={image_size} ({image_size/1048576:.2f}MiB) flags={flags:#x} magic={magic!r} pe_off={pe_off:#x}")
        print(f"    size - image_size = {len(k)-image_size}")
    lnz = last_nonzero(k)
    print(f"    last nonzero byte at {lnz} (trailing zeros {len(k)-lnz})")
    for name, magic in [('DTB d00dfeed', b'\xd0\x0d\xfe\xed'), ('gzip', b'\x1f\x8b\x08'),
                        ('lz4 frame', b'\x04\x22\x4d\x18'), ('xz', b'\xfd7zXZ\x00'),
                        ('IKCFG_ST', b'IKCFG_ST'), ('Linux version', b'Linux version ')]:
        hits = find_all(k, magic)
        if hits:
            extra = ''
            if name == 'Linux version':
                s = k[hits[0]:hits[0]+90].split(b'\x00')[0]
                extra = ' ' + s.decode(errors='replace')
            print(f"    {name}: {len(hits)} hit(s) at {hits[:8]}{extra}")
    # nonzero run map in 1MiB blocks (find appended blobs / padding)
    blocks = []
    for off in range(0, len(k), 1048576):
        blk = k[off:off+1048576]
        nz = len(blk) - blk.count(0)
        blocks.append(f"{off//1048576}:{nz*100//max(len(blk),1)}%")
    print(f"    1MiB nonzero%: {' '.join(blocks)}")

def parse(path):
    data = open(path, 'rb').read()
    print(f"== {path} size={len(data)} sha256={hashlib.sha256(data).hexdigest()}")
    assert data[:8] == b'ANDROID!', 'bad magic'
    ks, rs = struct.unpack_from('<II', data, 8)
    osv, hs = struct.unpack_from('<II', data, 16)
    reserved = struct.unpack_from('<4I', data, 24)
    hv = struct.unpack_from('<I', data, 40)[0]
    cmdline = data[44:44+1536]
    print(f"  header: kernel_size={ks} ramdisk_size={rs} os_version={osv:#x} header_size={hs} "
          f"reserved={reserved} header_version={hv}")
    print(f"  cmdline nonzero bytes={len(cmdline)-cmdline.count(0)} cmdline={cmdline.split(bytes(1))[0]!r}")
    print(f"  header page bytes 1580..4096 nonzero={len(data[1580:PAGE])-data[1580:PAGE].count(0)}")
    koff, roff = PAGE, PAGE + align(ks)
    rend = roff + rs
    content_end = PAGE + align(ks) + align(rs)
    print(f"  kernel@{koff}..{koff+ks} ramdisk@{roff}..{rend} aligned_content_end={content_end}")
    print(f"  ramdisk sha256={hashlib.sha256(data[roff:rend]).hexdigest()}")
    print(f"  kernel pad nonzero={len(data[koff+ks:roff])-data[koff+ks:roff].count(0)} "
          f"ramdisk pad nonzero={len(data[rend:content_end])-data[rend:content_end].count(0)}")
    tail = data[content_end:]
    print(f"  tail after content: {len(tail)} bytes, nonzero={len(tail)-tail.count(0)}, "
          f"last nonzero at {content_end+last_nonzero(tail) if tail else content_end}")
    # AVB hash footer: 64-byte struct at very end, magic 'AVBf'
    foot = data[-64:]
    print(f"  last64 hex={foot.hex()}")
    if foot[:4] == b'AVBf':
        vmaj, vmin = struct.unpack_from('>II', foot, 4)
        orig, voff, vsz = struct.unpack_from('>QQQ', foot, 12)
        print(f"  AVB FOOTER PRESENT: version={vmaj}.{vmin} original_image_size={orig} "
              f"vbmeta_offset={voff} vbmeta_size={vsz}")
        vb = data[voff:voff+16]
        print(f"  vbmeta blob at footer offset starts: {vb!r}")
    else:
        print(f"  AVB footer: ABSENT (last64 magic={foot[:4]!r})")
    hits = find_all(data, b'AVBf')
    print(f"  'AVBf' occurrences in whole image: {hits}")
    hits = find_all(data, b'AVB0')
    print(f"  'AVB0' occurrences in whole image: {hits}")
    kernel_anatomy(data[koff:koff+ks], 'kernel segment')

for p in sys.argv[1:]:
    parse(p)
