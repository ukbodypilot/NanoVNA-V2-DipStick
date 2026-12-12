/* Host smoke test for localization and the strip renderer. */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "dt_i18n.h"
#include "dt_gfx.h"
#ifdef DT_I18N_BASELINE
#include "dt_i18n_reference.h"
#include "dt_i18n_test_keys.h"
#endif

_Static_assert(sizeof(dt_glyph_t) == 7, "glyph metrics must have no padding");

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

static void check_small_glyphs(const char *key, unsigned count, uint16_t *buffer) {
    const char *s = dt_translate(key);
    assert(dt_text_width_raw(&dt_font_small, s) == (int)count * 14);
    assert(dt_text_width(&dt_font_smallb, key) == (int)count * 14);
    // Exercise black-on-white (Day) and white-on-black themes, normal
    // and bold small fonts, with both one-row and multi-row LCD strips.
    for (int day = 0; day <= 1; day++) {
        uint16_t fg = day ? 0 : 0xffff, bg = day ? 0xffff : 0;
        dt_gfx_begin(bg);
        dt_text_raw(0, 0, day ? &dt_font_small : &dt_font_smallb, fg, DT_LEFT, s);
        dt_gfx_render(0, 15, buffer, DT_DW * 8, capture);
        memcpy(reference, frame, sizeof(frame));
        dt_gfx_render(0, 15, buffer, DT_DW, capture);
        assert(!memcmp(frame, reference, sizeof(frame)));
        const char *p = s;
        for (unsigned x = 0; x < count * 14; x += 14) {
            assert(*p);
            const uint8_t *bits = dt_zh_glyph(dt_next_codepoint(&p));
            assert(bits);
            uint16_t rows[14];
            dt_zh_rows(bits, rows);
            unsigned ink = 0;
            for (int y = 0; y < 14; y++) {
                for (int c = 0; c < 14; c++) {
                    int set = !!(rows[y] & (1u << (13-c)));
                    assert(frame[y * DT_DW + x + c] == (set ? fg : bg));
                    ink += set;
                }
            }
            assert(ink > 0 && ink < 196);
        }
        assert(!*p);
        for (int y = 0; y < 15; y++)
            for (unsigned x = 0; x < DT_DW; x++)
                if (y == 14 || x >= count * 14)
                    assert(frame[y * DT_DW + x] == bg);
        assert(!dt_gfx_overflow());
    }
}

#ifdef DT_I18N_BASELINE
static void check_baseline(void) {
    const unsigned glyph_count = sizeof(dt_zh_codepoints)/sizeof(dt_zh_codepoints[0]);
    const unsigned key_count = sizeof(dt_test_keys)/sizeof(dt_test_keys[0]);
    assert(glyph_count == sizeof(dt_zh_bitmaps)/sizeof(dt_zh_bitmaps[0]));
    assert(key_count == sizeof(dt_zh_strings)/sizeof(dt_zh_strings[0]));
    for (unsigned i = 0; i < glyph_count; ++i) {
        const uint8_t *packed = dt_zh_glyph(dt_zh_codepoints[i]);
        assert(packed);
        uint16_t rows[14];
        dt_zh_rows(packed, rows);
        for (unsigned y = 0; y < 14; ++y) {
            unsigned expected = 0;
            for (unsigned x = 0; x < 14; ++x) {
                unsigned bit = y * 14 + x;
                expected = (expected << 1) |
                    !!(dt_zh_bitmaps[i][bit / 8] & (0x80u >> (bit % 8)));
            }
            assert(rows[y] == expected);
        }
    }
    assert(!dt_zh_glyph(0xffff));
    for (unsigned i = 0; i < key_count; ++i) {
        assert(strlen(dt_test_keys[i]) == dt_zh_strings[i].len);
        uint32_t hash = 2166136261u;
        for (const unsigned char *p = (const unsigned char *)dt_test_keys[i]; *p; ++p)
            hash = (hash ^ *p) * 16777619u;
        assert(hash == dt_zh_strings[i].hash);
        assert(!strcmp(dt_translate(dt_test_keys[i]),
                       (const char *)dt_zh_pool + dt_zh_strings[i].offset));
    }
}
#endif

static void check_translation(const char *key, const char *expected) {
    const char *actual = dt_translate(key);
    while (*actual && *expected)
        assert(dt_next_codepoint(&actual) == dt_next_codepoint(&expected));
    assert(!*actual && !*expected);
}

int main(void) {
    static uint32_t memory[4096];
    static uint16_t buffer[DT_DW*8];
    const char *key = "Antenna Check";
    dt_lang_set(false);
    assert(!strcmp(dt_translate(key), key));
    dt_lang_set(true);
#ifdef DT_I18N_BASELINE
    check_baseline();
#endif
    const char *s = dt_translate(key);
    assert(strcmp(s,key));
    assert(!strcmp(dt_translate("123.45 MHz"),"123.45 MHz"));
    assert(!strcmp(dt_translate("HF ALL"), "HF ALL"));
    assert(!strcmp(dt_translate("HF all bands"), "HF all bands"));
    check_translation("This band only", "当前波段");
    check_translation("Smith Chart", "史密斯圆图");
    check_translation("R + jX Chart", "电阻电抗图");
    check_translation("NO DIP", "无明显谷值");
    check_translation("MARKER", "光标");
    check_translation("S11 \x80 lower port, right side", "S11，右侧下端口");
    check_translation("PORT 2 (upper) is not used", "端口 2（上）未使用");
    check_translation("Screw the OPEN onto PORT 1, the lower connector on the right side. Finger-tight is enough.", "将开路件接到右侧下方的端口 1，手拧紧即可。");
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
    check_small_glyphs("Antenna Check", 4, buffer);
    check_small_glyphs("DAY", 2, buffer);
    check_small_glyphs("one freq", 2, buffer);
    dt_lang_set(false);
    assert(!strcmp(dt_translate(key),key));
    return 0;
}
