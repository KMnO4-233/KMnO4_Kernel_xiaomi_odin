#!/usr/bin/env python3
"""Compare self-built .ko set vs stock vendor_boot first-stage modules.

Read-only: parses vendor_boot.img vendor ramdisk (gzip cpio) in memory,
extracts lib/modules/**.ko names/sizes/vermagic + modules.load order, and
compares with .ko files under a kernel build output dir.
Usage: compare_modules.py <vendor_boot.img> <build_out_dir>
"""
import gzip, os, re, struct, sys

def align(x, a=4):
    return (x + a - 1) // a * a

def cpio_entries(data):
    off = 0
    while off + 110 <= len(data) and data[off:off+6] in (b'070701', b'070702'):
        f = [int(data[off+6+i*8:off+14+i*8], 16) for i in range(13)]
        namesize, filesize = f[11], f[6]
        name = data[off+110:off+110+namesize-1].decode(errors='replace')
        body = off + align(110 + namesize)
        if name == 'TRAILER!!!':
            break
        yield name, data[body:body+filesize]
        off = body + align(filesize)

def vermagic(blob):
    m = re.search(rb'vermagic=([^\x00]+)', blob)
    return m.group(1).decode(errors='replace') if m else '(none)'

def main():
    vb_path, out_dir = sys.argv[1], sys.argv[2]
    data = open(vb_path, 'rb').read()
    assert data[:8] == b'VNDRBOOT'
    hv, page = struct.unpack_from('<II', data, 8)
    ramdisk_size = struct.unpack_from('<I', data, 24)[0]
    rd = gzip.decompress(data[page:page+ramdisk_size])

    stock = {}       # basename -> (path, size, vermagic)
    load_order = []  # (modules.load path, [names])
    for name, body in cpio_entries(rd):
        if name.endswith('.ko'):
            stock[os.path.basename(name)] = (name, len(body), vermagic(body))
        elif name.endswith('modules.load'):
            load_order.append((name, body.decode().split()))

    built = {}
    for root, _, files in os.walk(out_dir):
        for fn in files:
            if fn.endswith('.ko'):
                p = os.path.join(root, fn)
                blob = open(p, 'rb').read()
                built[fn] = (os.path.relpath(p, out_dir), len(blob), vermagic(blob))

    print(f'stock vendor ramdisk .ko: {len(stock)}')
    for lf, names in load_order:
        print(f'{lf}: {len(names)} entries')
    print(f'self-built .ko under {out_dir}: {len(built)}')
    print()
    print('== stock modules.load order vs built ==')
    seen = set()
    for lf, names in load_order:
        print(f'-- {lf}')
        for i, n in enumerate(names, 1):
            seen.add(n)
            s = stock.get(n)
            b = built.get(n)
            print(f'{i:3} {n:36} stock={s[1] if s else "-":>9} '
                  f'built={b[1] if b else "MISSING":>9} '
                  f'vermagic_stock={s[2] if s else "-"}')
    print()
    print('== stock .ko not in any modules.load ==')
    for n in sorted(set(stock) - seen):
        print(f'{n:36} stock={stock[n][1]:>9} built={built[n][1] if n in built else "MISSING"}')
    print()
    print('== built .ko not in stock vendor ramdisk ==')
    for n in sorted(set(built) - set(stock)):
        print(f'{n:36} built={built[n][1]:>9} {built[n][0]} vermagic={built[n][2]}')
    print()
    vm_stock = sorted({v[2] for v in stock.values()})
    vm_built = sorted({v[2] for v in built.values()})
    print('vermagic stock:', vm_stock)
    print('vermagic built:', vm_built)

if __name__ == '__main__':
    main()
