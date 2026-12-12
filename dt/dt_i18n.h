/* Display-only localization. Legacy bytes 0x80..0x84 remain single-byte glyphs; 0x85/86 prefix the generated CJK subset. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
void dt_lang_set(bool chinese);
bool dt_lang_zh(void);
const char *dt_translate(const char *s);
unsigned dt_char_bytes(const char *s);
uint16_t dt_next_codepoint(const char **s);
// Opaque packed glyph record; NULL for missing codepoints.
const uint8_t *dt_zh_glyph(uint16_t cp);
void dt_zh_rows(const uint8_t *packed, uint16_t rows[14]);
#ifdef __cplusplus
}
#endif
