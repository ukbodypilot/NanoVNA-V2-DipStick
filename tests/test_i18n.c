/* Host smoke test for localization and the strip renderer. */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "dt_i18n.h"
#include "dt_gfx.h"

static uint32_t pixels;
static void flush(int y, int h, const uint16_t *buf) {
    (void)y;
    for (int i=0;i<h*DT_DW;i++) if (buf[i]) pixels++;
}


// Capture the actual LCD strip output, including the rows near strip boundaries.
static uint16_t frame[15 * DT_DW], reference[15 * DT_DW];
static void capture(int y, int h, const uint16_t *buf) {
    memcpy(frame + y * DT_DW, buf, h * DT_DW * sizeof(*buf));
}

static void check_small_glyphs(const char *s, uint16_t *buffer) {
    assert(dt_text_width_raw(&dt_font_small, s) == 4 * 12);
    dt_gfx_begin(0);
    dt_text_raw(0, 0, &dt_font_small, 0xffff, DT_LEFT, s);
    dt_gfx_render(0, 15, buffer, DT_DW * 8, capture);
    memcpy(reference, frame, sizeof(frame));
    dt_gfx_render(0, 15, buffer, DT_DW, capture);
    assert(!memcmp(frame, reference, sizeof(frame)));
    unsigned restored = 0;
    int x = 0;
    while (*s) {
        const uint8_t *bits = dt_zh_glyph(dt_next_codepoint(&s));
        assert(bits);
        for (int y = 0; y < 12; y++) {
            for (int c = 0; c < 12; c++) {
                int coverage = 0;
                // Independent reference: intersect every source cell with
                // this destination cell, including cells nearest-neighbor skips.
                for (int r = 0; r < 14; r++) {
                    int wy = (14*(y+1) < 12*(r+1) ? 14*(y+1) : 12*(r+1))
                           - (14*y > 12*r ? 14*y : 12*r);
                    if (wy <= 0) continue;
                    for (int k = 0; k < 14; k++) {
                        int wx = (14*(c+1) < 12*(k+1) ? 14*(c+1) : 12*(k+1))
                               - (14*c > 12*k ? 14*c : 12*k);
                        int i = r*14+k;
                        if (wx > 0 && (bits[i/8] & (0x80u >> (i%8))))
                            coverage += wx*wy;
                    }
                }
                int alpha = (coverage*20+98)/196;
                if (alpha > 15) alpha = 15;
                unsigned rb = (31*alpha+7)/15, g = (63*alpha+7)/15;
                uint16_t rgb = (uint16_t)((rb<<11)|(g<<5)|rb);
                uint16_t expected = (uint16_t)((rgb>>8)|(rgb<<8));
                assert(frame[(y+1)*DT_DW+x+c] == expected);
                int old = (y*14/12)*14+c*14/12;
                if (expected && !(bits[old/8] & (0x80u >> (old%8)))) restored++;
            }
        }
        x += 12;
    }
    assert(restored > 0);
    assert(!dt_gfx_overflow());
}

int main(void) {
    static uint32_t memory[4096];
    static uint16_t buffer[DT_DW*8];
    const char *key = "Antenna Check";
    dt_lang_set(false);
    assert(!strcmp(dt_translate(key), key));
    dt_lang_set(true);
    const char *s = dt_translate(key);
    assert(strcmp(s,key));
    assert(!strcmp(dt_translate("123.45 MHz"),"123.45 MHz"));
    assert(dt_char_bytes(s)==2);
    const char *p=s;
    unsigned n=0;
    while (*p) {
        uint16_t cp=dt_next_codepoint(&p);
        assert(dt_zh_glyph(cp));
        n++;
    }
    assert(n==4);
    assert(dt_text_width(&dt_font_big,key)==4*19);
    const char *legacy="\x80\x81\x82\x83\x84";
    for (unsigned i=0;i<5;i++) assert(dt_next_codepoint(&legacy)==0x80+i);
    dt_gfx_set_memory(memory,sizeof(memory));
    dt_gfx_begin(0);
    dt_text(20,20,&dt_font_big,0xffff,DT_LEFT,key);
    dt_gfx_render(0,60,buffer,sizeof(buffer)/sizeof(buffer[0]),flush);
    assert(pixels>0 && !dt_gfx_overflow());
    check_small_glyphs(s, buffer);
    dt_lang_set(false);
    assert(!strcmp(dt_translate(key),key));
    return 0;
}
