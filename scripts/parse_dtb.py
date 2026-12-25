#!/usr/bin/env python3
"""Read-only FDT/DTBO inspector: model/compatible/msm-id/board-id + GPU freq props.
Usage: parse_dtb.py <dtb.img|dtbo.img|vendor_boot.img> [...]
"""
import struct, sys, os

def parse_fdt(data, base=0):
    if data[base:base+4] != b'\xd0\x0d\xfe\xed':
        return None
    (magic, totalsize, off_struct, off_strings, off_rsv, ver, compat_ver,
     boot_cpuid, size_strings, size_struct) = struct.unpack_from('>10I', data, base)
    strings = data[base+off_strings:base+off_strings+size_strings]
    def get_str(o):
        end = strings.find(b'\x00', o)
        return strings[o:end].decode(errors='replace')
    props = []  # (path, name, raw)
    path = []
    pos = base + off_struct
    endpos = pos + size_struct
    while pos < endpos:
        token, = struct.unpack_from('>I', data, pos); pos += 4
        if token == 1:  # BEGIN_NODE
            end = data.find(b'\x00', pos)
            name = data[pos:end].decode(errors='replace')
            path.append(name)
            pos = base + ((end - base + 1 + 3) & ~3)
        elif token == 2:  # END_NODE
            if path: path.pop()
        elif token == 3:  # PROP
            length, nameoff = struct.unpack_from('>II', data, pos); pos += 8
            raw = data[pos:pos+length]
            props.append(('/'.join(path), get_str(nameoff), raw))
            pos = base + ((pos - base + length + 3) & ~3)
        elif token == 4:  # NOP
            pass
        elif token == 9:  # END
            break
        else:
            break
    return totalsize, props

def fmt(raw):
    # string list?
    if raw and raw[-1:] == b'\x00' and all(32 <= b < 127 or b == 0 for b in raw):
        return repr(raw.rstrip(b'\x00').decode(errors='replace').replace('\x00', ','))
    if len(raw) % 4 == 0 and 0 < len(raw) <= 64:
        vals = struct.unpack('>%dI' % (len(raw)//4), raw)
        return ' '.join(f'{v}({v:#x})' for v in vals)
    return f'<{len(raw)} bytes>'

INTEREST = {'model','compatible','qcom,msm-id','qcom,board-id','xiaomi,board-id',
            'qcom,gpu-freq','qcom,gpu-chipid','qcom,speed-bin','qcom,opp-hz',
            'operating-points','qcom,initial-pwrlevel','qcom,num-pwrlevels'}

def report(data, base, label):
    r = parse_fdt(data, base)
    if not r:
        print(f"{label}: not FDT at {base}"); return 0
    totalsize, props = r
    print(f"--- {label} offset={base} totalsize={totalsize} props={len(props)}")
    for path, name, raw in props:
        depth = path.count('/')
        if name in INTEREST and (depth <= 2 or 'gpu' in path.lower() or 'kgsl' in path.lower()):
            print(f"  {path or '/'} :: {name} = {fmt(raw)}")
    return totalsize

for p in sys.argv[1:]:
    data = open(p, 'rb').read()
    print(f"== {p} size={len(data)} ==")
    base_name = os.path.basename(p).lower()
    if 'dtbo' in base_name:
        magic,total,hdr,esz,count,eoff,page,ver = struct.unpack_from('>8I', data, 0)
        print(f"dtbo entries={count} total={total}")
        for i in range(count):
            dt_size, dt_offset = struct.unpack_from('>II', data, eoff+i*esz)
            report(data, dt_offset, f"dtbo[{i}] size={dt_size}")
    elif 'vendor_boot' in base_name:
        hv,page = struct.unpack_from('<II', data, 8)[0], struct.unpack_from('<I', data, 12)[0]
        ramdisk_size, = struct.unpack_from('<I', data, 24)
        dtb_size, = struct.unpack_from('<I', data, 2100)
        def align(x,a): return (x+a-1)//a*a
        doff = page + align(ramdisk_size, page)
        print(f"vendor_boot v{hv} dtb_offset={doff} dtb_size={dtb_size}")
        off = doff; idx = 0
        while off < doff + dtb_size:
            # skip padding zeros
            if data[off:off+4] != b'\xd0\x0d\xfe\xed':
                nxt = data.find(b'\xd0\x0d\xfe\xed', off, doff+dtb_size)
                if nxt < 0: break
                off = nxt
            sz = report(data, off, f"vendor_boot dtb[{idx}]")
            if not sz: break
            off += sz; idx += 1
    else:
        off = 0; idx = 0
        while off < len(data):
            if data[off:off+4] != b'\xd0\x0d\xfe\xed':
                nxt = data.find(b'\xd0\x0d\xfe\xed', off)
                if nxt < 0:
                    print(f"trailing non-FDT bytes from {off}: {len(data)-off}")
                    break
                print(f"gap {off}..{nxt} ({nxt-off} bytes)")
                off = nxt
            sz = report(data, off, f"dtb[{idx}]")
            if not sz: break
            off += sz; idx += 1
