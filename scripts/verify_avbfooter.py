#!/usr/bin/env python3
"""Verify AVB hash-footer boot images (stage05b branch prep).

Checks header v3 fields, kernel/ramdisk byte identity vs stock, AVBf
footer fields, vbmeta blob structure and hash-descriptor digest
self-consistency (digest == sha256(salt + image[:original_image_size])).
Read-only. Usage: verify_avbfooter.py <stock boot.img> <img> [<img>...]
"""
import hashlib, struct, sys

PAGE = 4096
def align(x, a=PAGE): return (x + a - 1) // a * a

def parse_vbmeta(blob, image, orig_size, label):
    assert blob[:4] == b'AVB0', f'{label}: vbmeta magic {blob[:4]!r}'
    vmaj, vmin = struct.unpack_from('>II', blob, 4)
    auth_sz, aux_sz = struct.unpack_from('>QQ', blob, 12)
    algo = struct.unpack_from('>I', blob, 28)[0]
    desc_off, desc_sz = struct.unpack_from('>QQ', blob, 96)
    rollback = struct.unpack_from('>Q', blob, 112)[0]
    flags, rb_loc = struct.unpack_from('>II', blob, 120)
    release = blob[128:176].split(b'\x00')[0]
    print(f'  vbmeta: libavb={vmaj}.{vmin} auth={auth_sz} aux={aux_sz} algo={algo} '
          f'desc_off={desc_off} desc_sz={desc_sz} rollback={rollback} flags={flags} '
          f'rb_loc={rb_loc} release={release!r} blob_len={len(blob)}')
    aux = blob[256:256 + aux_sz]
    pos, end = desc_off, desc_off + desc_sz
    n = 0
    while pos + 16 <= end:
        tag, nbf = struct.unpack_from('>QQ', aux, pos)
        body = aux[pos + 16:pos + 16 + nbf]
        if tag == 2:  # hash descriptor
            img_sz = struct.unpack_from('>Q', body, 0)[0]
            halgo = body[8:40].split(b'\x00')[0]
            pnl, sl, dl, dflags = struct.unpack_from('>IIII', body, 40)
            name = body[116:116 + pnl]
            salt = body[116 + pnl:116 + pnl + sl]
            digest = body[116 + pnl + sl:116 + pnl + sl + dl]
            calc = hashlib.sha256(salt + image[:img_sz]).digest()
            print(f'  desc[{n}] HASH partition={name!r} image_size={img_sz} algo={halgo!r} '
                  f'salt_len={sl} digest_len={dl} flags={dflags}')
            print(f'    salt={salt.hex()}')
            print(f'    digest={digest.hex()}')
            print(f'    sha256(salt+image[:image_size]) match: {calc == digest}')
            assert img_sz == orig_size, f'{label}: descriptor image_size != footer orig'
            assert calc == digest, f'{label}: digest mismatch'
        elif tag == 0:  # property
            kl, vl = struct.unpack_from('>QQ', body, 0)
            key = body[16:16 + kl]
            val = body[16 + kl + 1:16 + kl + 1 + vl]
            print(f'  desc[{n}] PROPERTY {key!r}={val!r}')
        else:
            print(f'  desc[{n}] tag={tag} num_bytes_following={nbf}')
        pos += 16 + nbf
        # descriptors are padded to 8-byte boundary in libavb
        pos = (pos + 7) // 8 * 8
        n += 1
    print(f'  descriptors parsed: {n}, aux padding after descriptors all zero: '
          f'{aux[end:] == bytes(len(aux) - end)}')

def check(stock, path):
    data = open(path, 'rb').read()
    print(f'== {path} size={len(data)} sha256={hashlib.sha256(data).hexdigest()}')
    assert data[:8] == b'ANDROID!'
    ks, rs = struct.unpack_from('<II', data, 8)
    osv, hs = struct.unpack_from('<II', data, 16)
    reserved = struct.unpack_from('<4I', data, 24)
    hv = struct.unpack_from('<I', data, 40)[0]
    sks, srs = struct.unpack_from('<II', stock, 8)
    sosv, _ = struct.unpack_from('<II', stock, 16)
    print(f'  header: kernel_size={ks} ramdisk_size={rs} os_version={osv:#x} '
          f'header_size={hs} reserved={reserved} header_version={hv}')
    print(f'  header page [0:4096) == stock header page: {data[:PAGE] == stock[:PAGE]}')
    koff, roff = PAGE, PAGE + align(ks)
    content_end = PAGE + align(ks) + align(rs)
    skoff, sroff = PAGE, PAGE + align(sks)
    print(f'  kernel segment == stock kernel segment: '
          f'{data[koff:koff+ks] == stock[skoff:skoff+sks]}')
    print(f'  ramdisk segment == stock ramdisk: '
          f'{data[roff:roff+rs] == stock[sroff:sroff+srs]} '
          f'(sha256 {hashlib.sha256(data[roff:roff+rs]).hexdigest()})')
    print(f'  content_end={content_end}')
    foot = data[-64:]
    assert foot[:4] == b'AVBf', f'{path}: no AVBf footer at EOF'
    vmaj, vmin = struct.unpack_from('>II', foot, 4)
    orig, voff, vsz = struct.unpack_from('>QQQ', foot, 12)
    print(f'  AVBf footer @EOF-64={len(data)-64}: version={vmaj}.{vmin} '
          f'original_image_size={orig} vbmeta_offset={voff} vbmeta_size={vsz} '
          f'reserved_zero={foot[36:] == bytes(28)}')
    assert orig == content_end and voff == content_end
    parse_vbmeta(data[voff:voff + vsz], data, orig, path)
    # region between blob end and footer must be zero
    mid = data[voff + vsz:len(data) - 64]
    print(f'  gap blob_end..footer: {len(mid)} bytes, all zero: {mid == bytes(len(mid))}')
    return data

stock = open(sys.argv[1], 'rb').read()
print(f'== STOCK {sys.argv[1]} size={len(stock)} sha256={hashlib.sha256(stock).hexdigest()}')
sfoot = stock[-64:]
sorig, svoff, svsz = struct.unpack_from('>QQQ', sfoot, 12)
print(f'  stock footer: orig={sorig} vbmeta_offset={svoff} vbmeta_size={svsz}')
parse_vbmeta(stock[svoff:svoff + svsz], stock, sorig, 'stock')

for p in sys.argv[2:]:
    data = check(stock, p)
    if len(data) == len(stock):
        # byte-diff ranges vs stock
        ranges, i = [], 0
        n = len(data)
        while i < n:
            if data[i] != stock[i]:
                j = i
                while j < n and data[j] != stock[j]:
                    j += 1
                ranges.append((i, j))
                i = j
            else:
                i += 1
        print(f'  diff vs stock: {len(ranges)} differing range(s), '
              f'total differing bytes={sum(b-a for a,b in ranges)}')
        for a, b in ranges:
            print(f'    [{a}, {b}) len={b-a}')
    else:
        print(f'  prefix[:{sorig}] == stock[:{sorig}]: {data[:sorig] == stock[:sorig]}')
print('ALL CHECKS PASSED')
