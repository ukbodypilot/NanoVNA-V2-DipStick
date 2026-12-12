/* GPL v3 or later. Generated text/glyph data stays in read-only flash. */
#include "dt_i18n.h"
#include "dt_i18n_generated.h"
#include <stddef.h>

static bool zh;
void dt_lang_set(bool chinese) { zh = chinese; }
bool dt_lang_zh(void) { return zh; }

const char *dt_translate(const char *s) {
  if (!zh || !s || !*s) return s;
  uint32_t hash = 2166136261u;
  unsigned len = 0;
  for (const unsigned char *p = (const unsigned char *)s; *p; ++p) {
    hash = (hash ^ *p) * 16777619u;
    ++len;
  }
  unsigned lo = 0, hi = sizeof(dt_zh_strings) / sizeof(dt_zh_strings[0]);
  while (lo < hi) {
    unsigned mid = lo + (hi - lo) / 2;
    if (dt_zh_strings[mid].hash < hash) lo = mid + 1;
    else hi = mid;
  }
  if (lo < sizeof(dt_zh_strings) / sizeof(dt_zh_strings[0]) &&
      dt_zh_strings[lo].hash == hash && dt_zh_strings[lo].len == len)
    return (const char *)dt_zh_pool + dt_zh_strings[lo].offset;
  return s;
}

unsigned dt_char_bytes(const char *s) {
  const unsigned char *p = (const unsigned char *)s;
  if ((*p == 0x85 || *p == 0x86) && p[1]) return 2;
  if (*p >= 0xe0 && *p <= 0xef && (p[1] & 0xc0) == 0x80 &&
      (p[2] & 0xc0) == 0x80) return 3;
  return *p ? 1 : 0;
}
uint16_t dt_next_codepoint(const char **s) {
  const unsigned char *p = (const unsigned char *)*s;
  unsigned n = dt_char_bytes(*s);
  uint16_t cp;
  if (n == 2) {
    unsigned i = (p[0] - 0x85u) * 255u + p[1] - 1u;
    cp = i < sizeof(dt_zh_codepoints) / sizeof(dt_zh_codepoints[0]) ? dt_zh_codepoints[i] : '?';
  } else cp = n == 3 ? ((p[0] & 15u) << 12) | ((p[1] & 63u) << 6) | (p[2] & 63u) : *p;
  *s += n;
  return cp;
}

const uint8_t *dt_zh_glyph(uint16_t cp) {
  unsigned lo = 0, hi = sizeof(dt_zh_codepoints) / sizeof(dt_zh_codepoints[0]);
  while (lo < hi) {
    unsigned mid = lo + (hi - lo) / 2;
    if (dt_zh_codepoints[mid] < cp) lo = mid + 1;
    else hi = mid;
  }
  return lo < sizeof(dt_zh_codepoints) / sizeof(dt_zh_codepoints[0]) &&
         dt_zh_codepoints[lo] == cp ? dt_zh_bitmaps[lo] : NULL;
}
