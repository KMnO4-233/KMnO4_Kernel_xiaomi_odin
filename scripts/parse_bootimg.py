#!/usr/bin/env python3
"""Read-only parser for Android boot/vendor_boot/dtbo/vbmeta images.
Only reads bytes; never executes anything from the firmware.
Usage: parse_bootimg.py <image> [<image>...]
"""
import gzip, io, lzma, struct, sys, os, re

def align(x, a): return (x + a - 1) // a * a

def os_version(v):
    a = (v >> 25) & 0x7f; b = (v >> 18) & 0x7f; c = (v >> 11) & 0x7f
    y = ((v >> 4) & 0x7f) + 2000; m = v & 0x0f
    return f"{a}.{b}.{c} patch {y}-{m:02d}"

def list_cpio(data, label):
    # newc cpio listing
    names = []; off = 0
    while off + 110 <= len(data):
        if data[off:off+6] not in (b'070701', b'070702'):
            break
        try:
            fields = [int(data[off+6+i*8:off+14+i*8], 16) for i in range(13)]
        except ValueError:
            break
        namesize, filesize = fields[11], fields[6]
        name = data[off+110:off+110+namesize-1].decode(errors='replace')
        if name == 'TRAILER!!!':
            break
        names.append((name, filesize))
        off += align(110 + namesize, 4) + align(filesize, 4)
    print(f"  {label}: cpio entries={len(names)}")
    for n, s in names:
        print(f"    {s:>10}  {n}")
    # modules.load contents if present (re-walk to extract small text files)
    off = 0
    while off + 110 <= len(data):
        if data[off:off+6] not in (b'070701', b'070702'): break
        fields = [int(data[off+6+i*8:off+14+i*8], 16) for i in range(13)]
        namesize, filesize = fields[11], fields[6]
        name = data[off+110:off+110+namesize-1].decode(errors='replace')
        body_off = off + align(110 + namesize, 4)
        if name.endswith(('modules.load', 'modules.load.recovery', 'modules.dep', 'modules.alias')) and filesize < 200000:
            print(f"  --- {name} ---")
            print(data[body_off:body_off+filesize].decode(errors='replace'))
        if name == 'TRAILER!!!': break
        off = body_off + align(filesize, 4)
    return names

def try_decompress(data, label):
    for name, fn in [('gzip', gzip.decompress), ('xz', lzma.decompress)]:
        try:
            out = fn(data)
            print(f"  {label}: {name} decompressed {len(data)} -> {len(out)}")
            return out
        except Exception:
            pass
    # lz4 frame magic 04 22 4d 18 ; try python lz4 if available
    if data[:4] == b'\x04\x22\x4d\x18':
        try:
            import lz4.frame
            out = lz4.frame.decompress(data)
            print(f"  {label}: lz4 decompressed {len(data)} -> {len(out)}")
            return out
        except Exception as e:
            print(f"  {label}: lz4 frame detected but decompress failed: {e}")
    if data[:6] in (b'070701', b'070702'):
        print(f"  {label}: uncompressed cpio")
        return data
    print(f"  {label}: unknown compression, magic={data[:8].hex()}")
    return None

def parse_boot(data, path):
    print(f"== {path} size={len(data)} ==")
    if data[:8] != b'ANDROID!':
        print(f"  not boot image, magic={data[:16]!r}"); return
    # header v3/v4 layout differs
    kernel_size, ramdisk_size = struct.unpack_from('<II', data, 8)
    os_ver, header_size = struct.unpack_from('<II', data, 16)
    # v0-v2: kernel_addr@12... detect via header_version field offset differs:
    # v3: magic8 kernel_size4 ramdisk_size4 os_version4 header_size4 reserved16 header_version4 cmdline1536
    # v0-2: magic8 kernel_size4 kernel_addr4 ramdisk_size4 ramdisk_addr4 second_size4 second_addr4 tags_addr4 page_size4 header_version4 os_version4 name16 cmdline512 ...
    # Heuristic: read both candidate header_version positions
    hv_v3 = struct.unpack_from('<I', data, 40)[0]
    hv_v0 = struct.unpack_from('<I', data, 40)[0]  # same offset 40 in v0-2 too (page_size@36, hv@40)
    print(f"  header_version(candidate@40)={hv_v3}")
    if hv_v3 >= 3:
        page = 4096
        cmdline = data[44:44+1536].split(b'\x00')[0].decode(errors='replace')
        print(f"  boot header v{hv_v3}: kernel_size={kernel_size} ramdisk_size={ramdisk_size} os={os_version(os_ver)} header_size={header_size} page=4096(fixed)")
        print(f"  cmdline: {cmdline}")
        koff = page; roff = koff + align(kernel_size, page)
        print(f"  kernel offset={koff} ramdisk offset={roff}")
        print(f"  kernel magic: {data[koff:koff+4].hex()} (arm64 Image 'MZ' + text_offset; gzip 1f8b)")
        if ramdisk_size:
            rd = try_decompress(data[roff:roff+ramdisk_size], 'ramdisk')
            if rd: list_cpio(rd, 'ramdisk')
        if hv_v3 >= 4:
            sig_size = struct.unpack_from('<I', data, 1580)[0] if len(data) > 1584 else 0
            print(f"  v4 signature_size={sig_size}")
    else:
        (ks, kaddr, rs, raddr, ss, saddr, tags, page, hv, osv) = struct.unpack_from('<10I', data, 8)
        name = data[48:64].split(b'\x00')[0].decode(errors='replace')
        cmdline = data[64:64+512].split(b'\x00')[0].decode(errors='replace')
        extra = data[576:576+1024].split(b'\x00')[0].decode(errors='replace')
        print(f"  boot header v{hv}: kernel={ks}@{kaddr:#x} ramdisk={rs}@{raddr:#x} second={ss} tags={tags:#x} page={page} os={os_version(osv)} name={name}")
        print(f"  cmdline: {cmdline} {extra}")
        off = page
        print(f"  kernel offset={off} magic={data[off:off+4].hex()}")
        off += align(ks, page); roff = off
        print(f"  ramdisk offset={roff}")
        if rs:
            rd = try_decompress(data[roff:roff+rs], 'ramdisk')
            if rd: list_cpio(rd, 'ramdisk')
        off += align(rs, page)
        if ss: off += align(ss, page)
        if hv >= 1:
            rec_size, rec_off = struct.unpack_from('<IQ', data, 1632)
            print(f"  recovery_dtbo size={rec_size} offset={rec_off}")
        if hv >= 2:
            dtb_size, dtb_addr = struct.unpack_from('<IQ', data, 1648)
            print(f"  dtb size={dtb_size} addr={dtb_addr:#x}")
            doff = off + (align(rec_size, page) if hv >= 1 and rec_size else 0)
            # dtb usually after recovery_dtbo; search FDT magic
            idx = data.find(b'\xd0\x0d\xfe\xed', page)
            print(f"  first FDT magic at offset={idx}")

def parse_vendor_boot(data, path):
    print(f"== {path} size={len(data)} ==")
    if data[:8] != b'VNDRBOOT':
        print(f"  not vendor_boot, magic={data[:16]!r}"); return
    hv, page, kaddr, raddr, ramdisk_size = struct.unpack_from('<5I', data, 8)
    cmdline = data[28:28+2048].split(b'\x00')[0].decode(errors='replace')
    tags, name_b = struct.unpack_from('<I16s', data, 2076)
    header_size, dtb_size = struct.unpack_from('<II', data, 2096)
    dtb_addr = struct.unpack_from('<Q', data, 2104)[0]
    name = name_b.split(b'\x00')[0].decode(errors='replace')
    print(f"  vendor_boot header v{hv}: page={page} kernel_addr={kaddr:#x} ramdisk_addr={raddr:#x} vendor_ramdisk_size={ramdisk_size} tags={tags:#x} name={name} header_size={header_size} dtb_size={dtb_size} dtb_addr={dtb_addr:#x}")
    print(f"  cmdline: {cmdline}")
    off = page
    print(f"  vendor ramdisk offset={off}")
    if hv == 3:
        rd = try_decompress(data[off:off+ramdisk_size], 'vendor_ramdisk')
        if rd: list_cpio(rd, 'vendor_ramdisk')
        doff = off + align(ramdisk_size, page)
        print(f"  dtb offset={doff} magic={data[doff:doff+4].hex()}")
        if dtb_size: scan_fdt(data[doff:doff+dtb_size], 'vendor_boot dtb')
    elif hv >= 4:
        table_size, entry_num, entry_size, bootconfig_size = struct.unpack_from('<4I', data, 2112)
        print(f"  v4: ramdisk_table size={table_size} entries={entry_num} entry_size={entry_size} bootconfig_size={bootconfig_size}")
        # fragments inside vendor ramdisk area; table after dtb
        doff = off + align(ramdisk_size, page)
        print(f"  dtb offset={doff} magic={data[doff:doff+4].hex()}")
        if dtb_size: scan_fdt(data[doff:doff+dtb_size], 'vendor_boot dtb')
        toff = doff + align(dtb_size, page)
        for i in range(entry_num):
            e = data[toff+i*entry_size: toff+(i+1)*entry_size]
            rsize, roffset, rtype = struct.unpack_from('<3I', e, 0)
            rname = e[12:44].split(b'\x00')[0].decode(errors='replace')
            board_id = struct.unpack_from('<16I', e, 44)
            print(f"  fragment[{i}] name={rname} type={rtype} size={rsize} offset_in_ramdisk={roffset} board_id={board_id}")
            rd = try_decompress(data[off+roffset:off+roffset+rsize], f'fragment {rname}')
            if rd: list_cpio(rd, f'fragment {rname}')

def scan_fdt(data, label):
    # extract printable strings of interest
    strs = re.findall(rb'[\x20-\x7e]{4,}', data)
    keys = [b'odin', b'lahaina', b'xiaomi', b'GPU', b'gpu', b'840', b'710', b'qcom,model', b'compatible']
    print(f"  {label}: size={len(data)} strings={len(strs)}")
    seen = set()
    for s in strs:
        low = s.lower()
        if any(k.lower() in low for k in keys) and s not in seen:
            seen.add(s)
            if len(seen) <= 120:
                print(f"    {s.decode(errors='replace')}")

def parse_dtbo(data, path):
    print(f"== {path} size={len(data)} ==")
    magic, total, header_size, entry_size, entry_count, entries_offset, page, version = struct.unpack_from('>8I', data, 0)
    print(f"  dtbo magic={magic:#x} total={total} header_size={header_size} entry_size={entry_size} entries={entry_count} entries_offset={entries_offset} page={page} version={version}")
    for i in range(entry_count):
        eoff = entries_offset + i * entry_size
        dt_size, dt_offset, ident, rev, custom = struct.unpack_from('>5I', data, eoff)
        custom_all = struct.unpack_from('>4I', data, eoff + 16)
        print(f"  entry[{i}] dt_size={dt_size} dt_offset={dt_offset} id={ident:#x} rev={rev:#x} custom={custom_all}")
        scan_fdt(data[dt_offset:dt_offset+dt_size], f'dtbo entry[{i}]')

def parse_vbmeta(data, path):
    print(f"== {path} size={len(data)} ==")
    if data[:4] != b'AVB0':
        print(f"  not vbmeta, magic={data[:16]!r}"); return
    req_libavb, = struct.unpack_from('>I', data, 4)
    auth_size, aux_size = struct.unpack_from('>QQ', data, 12)
    algo, = struct.unpack_from('>I', data, 28)
    print(f"  vbmeta required_libavb={req_libavb} auth_block={auth_size} aux_block={aux_size} algorithm={algo}")
    strs = re.findall(rb'[\x20-\x7e]{4,}', data[:min(len(data), 65536)])
    for s in strs[:80]:
        print(f"    {s.decode(errors='replace')}")

for p in sys.argv[1:]:
    data = open(p, 'rb').read()
    base = os.path.basename(p).lower()
    if 'vendor_boot' in base: parse_vendor_boot(data, p)
    elif 'dtbo' in base: parse_dtbo(data, p)
    elif 'vbmeta' in base: parse_vbmeta(data, p)
    elif 'boot' in base: parse_boot(data, p)
    else:
        print(f"== {p} size={len(data)} magic={data[:16]!r} ==")
        if data[:4] == b'\xd0\x0d\xfe\xed': scan_fdt(data, p)
