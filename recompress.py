#!/usr/bin/env python3
import argparse
import os
import struct
import sys
import numpy as np

HEADER_SIZE = 164
BPP_OFFSET = 26
DIM_OFFSET = 8

BPP_UNCOMPRESSED_BGRA = 3
BPP_DXT1 = 4
BPP_DXT5 = 6

ALREADY_COMPRESSED = {4, 5, 6}
UNSUPPORTED_PALETTE_OR_OTHER = {0, 1, 2, 7}

def _pack565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _unpack565(v):
    r = (v >> 11) & 0x1F
    g = (v >> 5) & 0x3F
    b = v & 0x1F
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


def _color_endpoints(rgb):
    lum = rgb[:, 0] * 0.299 + rgb[:, 1] * 0.587 + rgb[:, 2] * 0.114
    imin, imax = int(np.argmin(lum)), int(np.argmax(lum))
    return rgb[imax], rgb[imin]


def _encode_color_block(rgb, force_3color=False):
    c0, c1 = _color_endpoints(rgb)
    c0_565 = _pack565(*c0)
    c1_565 = _pack565(*c1)

    if force_3color:
        if c0_565 > c1_565:
            c0_565, c1_565 = c1_565, c0_565
    else:
        if c0_565 < c1_565:
            c0_565, c1_565 = c1_565, c0_565

    if c0_565 == c1_565:
        return c0_565, c1_565, 0

    r0, g0, b0 = _unpack565(c0_565)
    r1, g1, b1 = _unpack565(c1_565)

    if c0_565 > c1_565:
        palette = np.array([
            [r0, g0, b0],
            [r1, g1, b1],
            [(2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3],
            [(r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3],
        ])
    else:
        palette = np.array([
            [r0, g0, b0],
            [r1, g1, b1],
            [(r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2],
            [0, 0, 0],
        ])

    d = ((rgb[:, None, :].astype(np.int32) - palette[None, :, :]) ** 2).sum(axis=2)
    indices = d.argmin(axis=1).astype(np.uint32)

    packed = 0
    for i, ix in enumerate(indices):
        packed |= int(ix) << (2 * i)
    return c0_565, c1_565, packed


def _encode_alpha_block_dxt5(alpha):
    a0, a1 = int(alpha.max()), int(alpha.min())
    if a0 == a1:
        abits = 0
    else:
        apal = [
            a0, a1,
            (6 * a0 + 1 * a1) // 7, (5 * a0 + 2 * a1) // 7,
            (4 * a0 + 3 * a1) // 7, (3 * a0 + 4 * a1) // 7,
            (2 * a0 + 5 * a1) // 7, (1 * a0 + 6 * a1) // 7,
        ]
        apal = np.array(apal)
        ad = np.abs(alpha[:, None].astype(np.int32) - apal[None, :])
        aidx = ad.argmin(axis=1)
        abits = 0
        for i, ix in enumerate(aidx):
            abits |= int(ix) << (3 * i)
    return struct.pack('<BB', a0, a1) + abits.to_bytes(6, 'little')


def _block_is_opaque(alpha, threshold=255):
    return bool((alpha >= threshold).all())


def _block_is_binary_alpha(alpha):
    return bool(((alpha == 0) | (alpha == 255)).all())


def encode_dxt1_block(block_rgba):
    pixels = block_rgba.reshape(16, 4).astype(np.int32)
    rgb = pixels[:, :3]
    alpha = pixels[:, 3]

    punch_through = _block_is_binary_alpha(alpha) and not _block_is_opaque(alpha)
    c0, c1, packed = _encode_color_block(rgb, force_3color=punch_through)

    if punch_through:
        r0, g0, b0 = _unpack565(min(c0, c1) if c0 > c1 else c0)
        c0v, c1v = (c1, c0) if c0 > c1 else (c0, c1)
        rr0, gg0, bb0 = _unpack565(c0v)
        rr1, gg1, bb1 = _unpack565(c1v)
        palette = np.array([
            [rr0, gg0, bb0],
            [rr1, gg1, bb1],
            [(rr0 + rr1) // 2, (gg0 + gg1) // 2, (bb0 + bb1) // 2],
            [0, 0, 0],
        ])
        d = ((rgb[:, None, :] - palette[None, :, :]) ** 2).sum(axis=2)
        idx = d.argmin(axis=1)
        idx = np.where(alpha == 0, 3, idx)
        packed = 0
        for i, ix in enumerate(idx):
            packed |= int(ix) << (2 * i)
        c0, c1 = c0v, c1v

    return struct.pack('<HHI', c0, c1, packed)


def encode_dxt5_block(block_rgba):
    pixels = block_rgba.reshape(16, 4).astype(np.int32)
    rgb = pixels[:, :3]
    alpha = pixels[:, 3]
    c0, c1, packed = _encode_color_block(rgb, force_3color=False)
    color_block = struct.pack('<HHI', c0, c1, packed)
    alpha_block = _encode_alpha_block_dxt5(alpha)
    return alpha_block + color_block


def _iter_blocks(rgba_bytes, w, h):
    arr = np.frombuffer(rgba_bytes, dtype=np.uint8).reshape(h, w, 4)
    ph, pw = (h + 3) // 4 * 4, (w + 3) // 4 * 4
    padded = np.zeros((ph, pw, 4), dtype=np.uint8)
    padded[:h, :w] = arr
    for by in range(0, ph, 4):
        for bx in range(0, pw, 4):
            yield padded[by:by + 4, bx:bx + 4]


def encode_dxt1(rgba_bytes, w, h):
    return b"".join(encode_dxt1_block(b) for b in _iter_blocks(rgba_bytes, w, h))


def encode_dxt5(rgba_bytes, w, h):
    return b"".join(encode_dxt5_block(b) for b in _iter_blocks(rgba_bytes, w, h))

def choose_target_format(mip0_bgra, w, h):
    """Inspect mip0 alpha to decide DXT1 (opaque/punch-through) vs DXT5."""
    arr = np.frombuffer(mip0_bgra, dtype=np.uint8).reshape(h, w, 4)
    alpha = arr[:, :, 3]
    if (alpha == 255).all():
        return BPP_DXT1, "opaque -> DXT1"
    if ((alpha == 0) | (alpha == 255)).all():
        return BPP_DXT1, "binary alpha -> DXT1 (punch-through)"
    return BPP_DXT5, "smooth alpha -> DXT5"


def recompress_dtx(data):
    if len(data) < HEADER_SIZE:
        return None, "file smaller than header size, not a valid DTX"

    header = data[:HEADER_SIZE]
    width, height, mipmaps = struct.unpack('<HHH', header[DIM_OFFSET:DIM_OFFSET + 6])
    bpp_ident = header[BPP_OFFSET]

    if bpp_ident in ALREADY_COMPRESSED:
        return None, f"already compressed (BPPIdent={bpp_ident}), skipping"
    if bpp_ident in UNSUPPORTED_PALETTE_OR_OTHER:
        return None, f"palettized/other format (BPPIdent={bpp_ident}) not supported yet, skipping"
    if bpp_ident != BPP_UNCOMPRESSED_BGRA:
        return None, f"unrecognized BPPIdent={bpp_ident}, skipping to be safe"

    offset = HEADER_SIZE
    w, h = width, height
    mip_bgra = []
    for _ in range(mipmaps):
        size = w * h * 4
        chunk = data[offset:offset + size]
        if len(chunk) < size:
            return None, "truncated pixel data, file may be corrupt"
        mip_bgra.append((w, h, chunk))
        offset += size
        w, h = max(1, w // 2), max(1, h // 2)

    target_bpp, reason = choose_target_format(mip_bgra[0][2], mip_bgra[0][0], mip_bgra[0][1])

    new_payload = bytearray()
    for (mw, mh, bgra) in mip_bgra:
        arr = np.frombuffer(bgra, dtype=np.uint8).reshape(mh, mw, 4)
        rgba = arr[:, :, [2, 1, 0, 3]].copy()
        if target_bpp == BPP_DXT1:
            new_payload += encode_dxt1(rgba.tobytes(), mw, mh)
        else:
            new_payload += encode_dxt5(rgba.tobytes(), mw, mh)

    new_header = bytearray(header)
    new_header[BPP_OFFSET] = target_bpp
    new_data = bytes(new_header) + bytes(new_payload)

    info = {
        "width": width, "height": height, "mipmaps": mipmaps,
        "old_bpp": bpp_ident, "new_bpp": target_bpp, "reason": reason,
        "old_size": len(data), "new_size": len(new_data),
    }
    return new_data, info

def find_dtx_files(root, recursive):
    if recursive:
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                if f.lower().endswith(".dtx"):
                    yield os.path.join(dirpath, f)
    else:
        for f in os.listdir(root):
            if f.lower().endswith(".dtx"):
                full = os.path.join(root, f)
                if os.path.isfile(full):
                    yield full


def main():
    ap = argparse.ArgumentParser(description="BY R1Y3N Recompress uncompressed DTX textures to DXT1/DXT5, .bak originals kept.")
    ap.add_argument("folder", help="Folder containing .DTX files")
    ap.add_argument("--recursive", action="store_true", help="Recurse into subfolders (recursive)")
    ap.add_argument("--dry-run", action="store_true", help="Report only no ops")
    args = ap.parse_args()

    total_old = 0
    total_new = 0
    processed = 0
    skipped = 0

    for path in find_dtx_files(args.folder, args.recursive):
        bak_path = path + ".bak"
        if os.path.exists(bak_path):
            print(f"[SKIP] {path}  (already processed, .bak exists)")
            skipped += 1
            continue

        with open(path, "rb") as f:
            data = f.read()

        new_data, info = recompress_dtx(data)
        if new_data is None:
            print(f"[SKIP] {path}  ({info})")
            skipped += 1
            continue

        pct = 100 * (1 - info["new_size"] / info["old_size"])
        print(f"[OK]   {path}")
        print(f"       {info['width']}x{info['height']} mips={info['mipmaps']}  "
              f"BPPIdent {info['old_bpp']} -> {info['new_bpp']}  ({info['reason']})")
        print(f"       {info['old_size']} B -> {info['new_size']} B  ({pct:.1f}% smaller)")

        total_old += info["old_size"]
        total_new += info["new_size"]
        processed += 1

        if not args.dry_run:
            os.rename(path, bak_path)
            with open(path, "wb") as f:
                f.write(new_data)

    print()
    print(f"Processed: {processed}   Skipped: {skipped}")
    if total_old:
        pct = 100 * (1 - total_new / total_old)
        print(f"Total: {total_old} B -> {total_new} B  ({pct:.1f}% smaller)")
    if args.dry_run:
        print("(dry run -- no files were modified)")


if __name__ == "__main__":
    main()
