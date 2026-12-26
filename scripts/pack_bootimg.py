#!/usr/bin/env python3
"""Pack an Android boot image header v3 (odin stock layout).

Stage 4: self-built 5.4 Image + stock ramdisk, parameters taken from the
stock boot.img (os_version, cmdline, header_size). Read-only w.r.t. stock;
never executes firmware content. Output is zero-padded to the stock file
size (192 MiB partition size) like the factory image.

Usage:
  pack_bootimg.py --kernel Image --stock-boot boot.img --out boot-kmno4.img
"""
import argparse, hashlib, os, struct, sys

PAGE = 4096
HEADER_SIZE = 1580  # v3: 8+4*4+16+4+1536

def align(x, a=PAGE):
    return (x + a - 1) // a * a


def make_avb_vbmeta_blob(image, partition_name, deterministic_salt=False):
    """Minimal AVB vbmeta blob (algorithm NONE) with one sha256 hash
    descriptor, mirroring the stock boot footer blob layout (896 B:
    256 B header + 640 B aux). Digest = sha256(salt + image).
    deterministic_salt derives the salt from the image so reruns are
    byte-identical (stock avbtool uses a random salt)."""
    if deterministic_salt:
        salt = hashlib.sha256(b'KMnO4-stage08:' + partition_name.encode()
                              + b':' + image).digest()
    else:
        salt = os.urandom(32)
    digest = hashlib.sha256(salt + image).digest()
    name = partition_name.encode()
    # AvbHashDescriptor body: image_size u64, hash_algorithm[32],
    # partition_name_len/salt_len/digest_len/flags u32 x4, reserved[60],
    # then name+salt+digest
    body = struct.pack('>Q', len(image)) + b'sha256' + b'\x00' * 26
    body += struct.pack('>IIII', len(name), len(salt), len(digest), 0)
    body += b'\x00' * 60 + name + salt + digest
    desc = struct.pack('>QQ', 2, len(body)) + body
    aux = desc + b'\x00' * (640 - len(desc))
    hdr = bytearray(256)
    hdr[0:4] = b'AVB0'
    struct.pack_into('>I', hdr, 4, 1)          # required_libavb_version_major
    struct.pack_into('>QQ', hdr, 12, 0, len(aux))  # auth block, aux block
    struct.pack_into('>I', hdr, 28, 0)         # algorithm NONE
    struct.pack_into('>QQ', hdr, 96, 0, len(desc))  # descriptors offset/size in aux
    return bytes(hdr) + aux

def make_avb_footer(original_image_size, vbmeta_offset, vbmeta_size):
    """64-byte AvbFooter: magic AVBf, version 1.0, sizes/offsets, reserved."""
    foot = struct.pack('>4sIIQQQ', b'AVBf', 1, 0,
                       original_image_size, vbmeta_offset, vbmeta_size)
    return foot + b'\x00' * (64 - len(foot))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kernel', required=True)
    ap.add_argument('--stock-boot', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pad-to', type=int, default=192 * 1024 * 1024,
                    help='zero-pad output to this size (default: boot partition 192MiB; 0 = trimmed, content only)')
    ap.add_argument('--avb-hash-footer', action='store_true',
                    help='append AVB hash footer like stock (algorithm NONE vbmeta blob + AVBf footer; with --pad-to = partition size the footer sits at partition end as stock, with --pad-to 0 blob+footer are appended right after content at file end)')
    ap.add_argument('--partition-name', default='boot')
    ap.add_argument('--deterministic-avb-salt', action='store_true',
                    help='derive AVB salt from image content (reproducible reruns)')
    args = ap.parse_args()

    stock = open(args.stock_boot, 'rb').read()
    if stock[:8] != b'ANDROID!':
        sys.exit('stock boot: bad magic')
    s_kernel, s_ramdisk = struct.unpack_from('<II', stock, 8)
    os_ver, header_size = struct.unpack_from('<II', stock, 16)
    hv = struct.unpack_from('<I', stock, 40)[0]
    if hv != 3 or header_size != HEADER_SIZE:
        sys.exit(f'stock boot: expected header v3/{HEADER_SIZE}, got v{hv}/{header_size}')
    cmdline = stock[44:44 + 1536]
    ramdisk_off = PAGE + align(s_kernel)
    ramdisk = stock[ramdisk_off:ramdisk_off + s_ramdisk]
    if len(ramdisk) != s_ramdisk:
        sys.exit('stock boot: ramdisk truncated')

    kernel = open(args.kernel, 'rb').read()
    if kernel[56:60] != b'ARM\x64':
        print(f'warning: kernel arm64 magic at 56 is {kernel[56:60]!r}, expected ARM\\x64')

    header = bytearray(PAGE)
    header[0:8] = b'ANDROID!'
    struct.pack_into('<II', header, 8, len(kernel), len(ramdisk))
    struct.pack_into('<II', header, 16, os_ver, HEADER_SIZE)
    # reserved[4] at 24..40 stay zero, as in stock
    struct.pack_into('<I', header, 40, 3)
    header[44:44 + 1536] = cmdline

    body = bytes(header) + kernel + b'\x00' * (align(len(kernel)) - len(kernel)) \
        + ramdisk + b'\x00' * (align(len(ramdisk)) - len(ramdisk))
    if args.pad_to and len(body) > args.pad_to:
        sys.exit(f'packed size {len(body)} exceeds partition {args.pad_to}')
    if args.avb_hash_footer:
        blob = make_avb_vbmeta_blob(body, args.partition_name,
                                    args.deterministic_avb_salt)
        footer = make_avb_footer(len(body), len(body), len(blob))
        if args.pad_to:
            # stock layout: blob right after content, footer at partition end
            out = body + blob
            out += b'\x00' * (args.pad_to - 64 - len(out)) + footer
        else:
            # trimmed: blob + footer appended right after content (file end)
            out = body + blob + footer
    elif args.pad_to:
        out = body + b'\x00' * (args.pad_to - len(body))
    else:
        out = body  # trimmed: header page + aligned kernel + aligned ramdisk only
    open(args.out, 'wb').write(out)
    print(f'kernel={len(kernel)} ramdisk={len(ramdisk)} (stock kernel={s_kernel})')
    print(f'os_version_raw={os_ver:#x} header=v3/{HEADER_SIZE} page={PAGE}')
    print(f'content_end={len(body)} out={args.out} size={len(out)}')
    print(f'sha256={hashlib.sha256(out).hexdigest()}')

if __name__ == '__main__':
    main()
