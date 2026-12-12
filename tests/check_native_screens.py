#!/usr/bin/env python3
"""Verify actual native LCD tiles against the independent raw reference font."""
import re
import sys
from pathlib import Path
from PIL import Image

def reference_glyphs(path):
    raw = path.read_text()
    cps = re.search(r'dt_zh_codepoints\[\]\s*=\s*\{(.*?)\};', raw, re.S)[1]
    bitmap = re.search(r'dt_zh_bitmaps\[\]\[25\]\s*=\s*\{(.*?)\};', raw, re.S)[1]
    chars = [chr(int(x, 16)) for x in re.findall(r'0x[0-9a-fA-F]+', cps)]
    cells = [bytes(map(int, re.findall(r'\d+', x))) for x in re.findall(r'\{([^}]+)\}', bitmap)]
    assert len(chars) == len(cells) and all(len(x) == 25 for x in cells)
    return dict(zip(chars, cells))

def verify_line(im, glyphs, text, x, y, size, fg):
    for c in text:
        if ord(c) < 128:
            x += 8
            continue
        raw = glyphs[c]
        for r in range(size):
            for col in range(size):
                bit = ((2*r+1)*14//(2*size))*14+(2*col+1)*14//(2*size)
                expected = fg if raw[bit//8] & (128 >> (bit%8)) else (0,0,0)
                assert im.getpixel((x+col,y+r)) == expected, (c,x+col,y+r)
        x += size

def main():
    reference, catalog, directory = map(Path, sys.argv[1:4])
    glyphs = reference_glyphs(reference)
    translations = dict(line.split('=>',1) for line in catalog.read_text().splitlines() if '=>' in line)
    white, yellow, grey = (255,255,255), (255,214,0), (180,178,180)
    dfu = Image.open(directory/'dfu-zh.png').convert('RGB')
    assert dfu.size == (320,480)
    for key, y, size, fg in [('FIRMWARE UPDATE',40,28,yellow), ('Bootloader ready.',130,20,white),
                            ('Connect USB and run',170,20,white), ('To cancel: switch off',250,20,grey),
                            ('and on again.',274,20,grey)]:
        verify_line(dfu,glyphs,translations[key],16,y,size,fg)
    for name,key in [('touch-1','Touch the cross, 1 of 3'),('touch-2','Touch the cross, 2 of 3'),
                     ('touch-3','Touch the cross, 3 of 3'),('touch-retry','Not clear, again: 1 of 3')]:
        im = Image.open(directory/(name+'-zh.png')).convert('RGB')
        assert im.size == (480,320)
        verify_line(im,glyphs,translations[key],130,142,18,white)
        verify_line(im,glyphs,translations['Press the jog in to cancel'],130,170,18,white)
    for name in ['dfu','touch-1','touch-2','touch-3','touch-retry']:
        en, zh = [Image.open(directory/(name+'-'+lang+'.png')).convert('RGB') for lang in ('en','zh')]
        assert en.size == zh.size and en.tobytes() != zh.tobytes(), name
        assert len(en.getcolors(480*480)) >= 2 and len(zh.getcolors(480*480)) >= 2, name

if __name__ == '__main__':
    main()
