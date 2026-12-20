/*
 * The calibration wizard's picture of the ports, for the Zeenko SAA-2N.
 * Included by dt_screens.c when DT_HOST_PORT_ARROW is defined, in place of
 * DipStick's H4 picture (ports on the short top edge). On the SAA-2N both SMA
 * ports are on a long side. Displays are mounted either way round, so which
 * side that is was found at the first start (dt_host.cpp, jog_ask): on the right with
 * PORT 1 (S11) below, or on the left with PORT 1 on top.
 * Defines port_arrow() and DT_PORT1_HINT, drawn in the band above y = 92, and
 * thru_arrow(), the THRU step's picture (DT-2.0): both ports joined by a cable.
 * The Plus4 has them on the right, PORT 1 below (checked on a real unit, issue #4):
 * its build skips the first-start questions and always draws that side.
 * GPL v3 or later.
 */
bool dt_ports_left(void);
#define DT_PORT1_HINT (dt_ports_left() ? "Screw the OPEN onto PORT 1, the upper connector on the left side. Finger-tight is enough." \
                                       : "Screw the OPEN onto PORT 1, the lower connector on the right side. Finger-tight is enough.")
static void port_arrow(void) {
  bool l = dt_ports_left();
  dt_text(18, 22, &dt_font_big, T->accent_text, DT_LEFT, "PORT 1");
  dt_text(18, 50, &dt_font_small, T->muted, DT_LEFT, l ? "S11 " MDOT " upper port, left side" : "S11 " MDOT " lower port, right side");
  dt_text(18, 66, &dt_font_small, T->muted, DT_LEFT, l ? "PORT 2 (lower) is not used here" : "PORT 2 (upper) is not used here");
  // the unit, upright, with its screen
  dt_frame(l ? 270 : 232, 6, 44, 80, 2, T->border);
  dt_rect(l ? 276 : 238, l ? 28 : 12, 32, 52, T->panel);
  // PORT 2 (not used) and PORT 1 sticking out of its side
  dt_rect(l ? 261 : 276, l ? 60 : 22, 9, 10, T->border);
  dt_rect(l ? 261 : 276, l ? 24 : 58, 9, 10, T->accent);
  // arrow pointing at PORT 1
  static const int16_t right[] = {288, 63, 300, 51, 300, 58, 314, 58, 314, 68, 300, 68, 300, 75};
  static const int16_t left[]  = {258, 29, 246, 17, 246, 24, 232, 24, 232, 34, 246, 34, 246, 41};
  dt_poly(l ? left : right, 7, T->accent);
}
#ifdef DT_S21
// The THRU step: PORT 1 and PORT 2 on the same side of the unit, joined by a cable
static void thru_arrow(void) {
  bool l = dt_ports_left();
  dt_text(18, 22, &dt_font_big, T->accent_text, DT_LEFT, "PORT 1 + 2");
  dt_text(18, 50, &dt_font_small, T->muted, DT_LEFT, "joined by a short cable");
  dt_text(18, 66, &dt_font_small, T->muted, DT_LEFT, l ? "both on the left side" : "both on the right side");
  dt_frame(l ? 270 : 232, 6, 44, 80, 2, T->border);
  dt_rect(l ? 276 : 238, l ? 28 : 12, 32, 52, T->panel);
  dt_rect(l ? 261 : 276, 24, 9, 10, T->accent);   // both ports
  dt_rect(l ? 261 : 276, 58, 9, 10, T->accent);
  // the cable: out of each port and round
  dt_rect(l ? 246 : 285, 27, 15, 4, T->accent);
  dt_rect(l ? 246 : 285, 61, 15, 4, T->accent);
  dt_rect(l ? 242 : 300, 27, 4, 38, T->accent);
}
#endif
