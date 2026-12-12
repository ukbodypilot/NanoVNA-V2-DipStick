#!/usr/bin/env python3
"""Generate the minimal Chinese bitmap subset and hashed display catalog.
Noto Sans CJK SC, SIL OFL 1.1; see dt/FONTS-LICENSE.md.
The renderer stores losslessly compressed 14x14 monochrome glyphs.
Translated strings use a two-byte subset encoding; source text remains UTF-8.
"""
import argparse
import pathlib
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]

def fnv(data):
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xffffffff
    return h

def encode_text(value, glyph_ids):
    out = bytearray()
    for c in value:
        if ord(c) < 128:
            out.append(ord(c))
        else:
            i = glyph_ids[c]
            out.extend((0x85 + i // 255, 1 + i % 255))
    out.append(0)
    return out

def emit_array(lines, ctype, name, values, cols=20):
    lines.append(f"static const {ctype} {name}[] = {{")
    for i in range(0, len(values), cols):
        lines.append("  " + ",".join(str(v) for v in values[i:i+cols]) + ",")
    lines.append("};")

def encode_rows(rows, dictionary):
    # 0..63: high six bits of a literal row, then its low eight bits.
    # 64..247: dictionary entry; 248..255: repeat previous row 1..8 times.
    out = bytearray()
    i = 0
    while i < 14:
        row = rows[i]
        if row in dictionary:
            out.append(64 + dictionary[row])
        else:
            out.extend((row >> 8, row & 255))
        j = i + 1
        while j < 14 and rows[j] == row:
            j += 1
        remain = j - i - 1
        while remain:
            n = min(remain, 8)
            out.append(247 + n)
            remain -= n
        i = j
    return out

def decode_rows(data, dictionary):
    rows = []
    i = 0
    while i < len(data):
        tag = data[i]
        i += 1
        if tag < 64:
            rows.append((tag << 8) | data[i])
            i += 1
        elif tag < 248:
            rows.append(dictionary[tag - 64])
        else:
            rows.extend([rows[-1]] * (tag - 247))
    assert len(rows) == 14
    return rows

def load_catalog(path):
    chars, hashes, keys = set(), set(), set()
    translations = []
    key_by_hash = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, value = line.split("=>", 1)
        raw = key.encode("ascii").decode("unicode_escape").encode("latin-1")
        h = fnv(raw)
        if not raw or not value or raw in keys or h in hashes:
            raise ValueError(f"Duplicate/empty key or hash collision: {key}")
        keys.add(raw)
        hashes.add(h)
        chars.update(c for c in value if ord(c) > 127)
        if len(raw) > 255:
            raise ValueError(f"Translation key exceeds uint8 length: {key}")
        key_by_hash[h] = raw
        translations.append((h, len(raw), value))
    ordered = sorted(chars)
    assert len(ordered) <= 510 and all(ord(c) <= 0xffff for c in chars)
    return translations, key_by_hash, ordered

def build_glyph_data(font, ordered):
    glyph_rows = []
    for c in ordered:
        # Rasterize outside the final cell first, so font overhangs are not
        # clipped by the bitmap boundary. Fit the actual ink, not its metrics.
        x0, y0, x1, y1 = font.getbbox(c)
        ink = Image.new("L", (x1-x0+4, y1-y0+4))
        ImageDraw.Draw(ink).text((2-x0, 2-y0), c, font=font, fill=255)
        ink = ink.crop(ink.getbbox())
        if ink.width > 14 or ink.height > 14:
            ink.thumbnail((14, 14), Image.Resampling.BOX)
        im = Image.new("L", (14, 14))
        im.paste(ink, ((14-ink.width)//2, (14-ink.height)//2))
        rows = [sum((im.getpixel((x,y)) >= 80) << (13-x) for x in range(14))
                for y in range(14)]
        if not any(rows):
            raise ValueError(f"Empty glyph: {c}")
        glyph_rows.append(rows)
    counts = Counter(row for glyph in glyph_rows for row in glyph)
    dictionary = sorted(counts, key=lambda row: (-counts[row], row))[:184]
    row_ids = {row: i for i, row in enumerate(dictionary)}
    packed, blocks = bytearray(), []
    for i, rows in enumerate(glyph_rows):
        if i % 8 == 0:
            blocks.append(len(packed))
        record = encode_rows(rows, row_ids)
        assert decode_rows(record, dictionary) == rows
        packed.append(len(record) + 1)  # record length includes this byte
        packed.extend(record)
    assert len(packed) < 65536
    # Independently verify random access through block offsets and lengths.
    for i, rows in enumerate(glyph_rows):
        pos = blocks[i // 8]
        for _ in range(i % 8):
            pos += packed[pos]
        assert decode_rows(packed[pos+1:pos+packed[pos]], dictionary) == rows
    return dictionary, blocks, packed

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    ap.add_argument("--index", type=int, default=2)
    ap.add_argument("--output", type=pathlib.Path, default=ROOT / "dt/dt_i18n_generated.h")
    ap.add_argument("--keys-output", type=pathlib.Path, help="Optional C test-key header")
    args = ap.parse_args()
    font = ImageFont.truetype(args.font, 14, index=args.index)
    if "CJK SC" not in font.getname()[0]:
        raise SystemExit("Expected Noto Sans CJK SC (select the correct TTC index)")
    translations, key_by_hash, ordered = load_catalog(ROOT / "dt/zh_CN.txt")
    entries, pool = [], bytearray()
    glyph_ids = {c: i for i,c in enumerate(ordered)}
    # Share exact strings and character-aligned suffixes. Offsets still point
    # at a NUL-terminated string; the MCU needs no string decompression.
    offsets = {}
    encoded = {v: encode_text(v, glyph_ids) for _, _, v in translations}
    for value in sorted(encoded, key=lambda v: (-len(v), v)):
        suffix_offset = next((off + len(encoded[other]) - len(encoded[value])
                              for other, off in offsets.items()
                              if other.endswith(value)), None)
        if suffix_offset is None:
            suffix_offset = len(pool)
            pool.extend(encoded[value])
        offsets[value] = suffix_offset
    for h, n, value in translations:
        entries.append((h, n, offsets[value]))
    assert len(pool) < 65536
    for (_, _, value), (_, _, off) in zip(translations, entries):
        decoded = []
        i = off
        while pool[i]:
            b = pool[i]
            i += 1
            if b in (0x85, 0x86):
                decoded.append(ordered[(b-0x85)*255+pool[i]-1])
                i += 1
            else:
                decoded.append(chr(b))
        assert "".join(decoded) == value
    lines = ["/* Generated by tools/gen_zh_font.py. Noto Sans CJK SC / OFL 1.1. */",
             "#pragma once", "#include <stdint.h>"]
    emit_array(lines, "uint8_t", "dt_zh_pool", pool)
    # Structure of arrays avoids struct padding and keeps 32-bit hashes aligned.
    sorted_entries = sorted(entries)
    emit_array(lines, "uint32_t", "dt_zh_hashes", [h for h, _, _ in sorted_entries], 8)
    emit_array(lines, "uint8_t", "dt_zh_lengths", [n for _, n, _ in sorted_entries])
    emit_array(lines, "uint16_t", "dt_zh_offsets", [off for _, _, off in sorted_entries])
    emit_array(lines, "uint16_t", "dt_zh_codepoints", [ord(c) for c in ordered], 12)
    dictionary, blocks, packed = build_glyph_data(font, ordered)
    emit_array(lines, "uint16_t", "dt_zh_row_dictionary", dictionary, 12)
    emit_array(lines, "uint16_t", "dt_zh_blocks", blocks, 12)
    emit_array(lines, "uint8_t", "dt_zh_packed", packed)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.keys_output:
        keys = ["#pragma once", "static const char *const dt_test_keys[] = {"]
        for h, _, _ in sorted_entries:
            escaped = "".join(f"\\x{b:02x}" for b in key_by_hash[h])
            keys.append(f'  "{escaped}",')
        keys.extend(["};", ""])
        args.keys_output.write_text("\n".join(keys), encoding="utf-8")
    glyph_size = len(packed) + 2 * (len(dictionary) + len(blocks))
    print(f"{len(entries)} strings, {len(ordered)} glyphs; "
          f"{len(pool)} bytes pool, {glyph_size} bytes packed glyphs; "
          f"{len(pool)+len(entries)*7+len(ordered)*2+glyph_size} bytes catalog+glyphs")

if __name__ == "__main__":
    main()
