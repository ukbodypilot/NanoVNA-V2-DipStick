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
    dt_lang_set(false);
    assert(!strcmp(dt_translate(key),key));
    return 0;
}
