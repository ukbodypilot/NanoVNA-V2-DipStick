/*
 * DipStick on the NanoVNA V2_2 / SAA-2N: the host side.
 *
 * Implements, on top of the V2 firmware, the NanoVNA-D functions DipStick's
 * modules call (declared for C in dt_host.h). The few pieces that need the
 * main loop's private state (blocking sweeps and calibration) are in
 * main2.cpp under DT_V2.
 *
 * GPL v3 or later.
 */
#include <string.h>
#include <mculib/fastwiring.hpp>
#include "../common.hpp"
#include "../globals.hpp"
#include "../main.hpp"
#include "../flash.hpp"
#include "../ili9341.hpp"
#include "../uihw.hpp"
#include "../ui.hpp"
#include "../plot.hpp"
#include "dt_shared.h"

using namespace mculib;

// Values from dt_host.h (NanoVNA-D's ui.c), which is C only
enum { EVT_SINGLE_CLICK_V2 = 0x01, EVT_DOWN_LONG_V2 = 0x04, EVT_UP_V2 = 0x10, EVT_DOWN_V2 = 0x20 };

// main2.cpp (DT_V2)
void dt_host_collect_blocking(int type);
void dt_host_sweep_blocking(void);
extern volatile uint32_t systemTimeCounter;

// Same layout as properties_t in dt_host.h (the C view of a slot header)
struct dt_props_view {
	uint32_t cal_f0, cal_f1, f0, f1;
	uint16_t cal_status_, sweep_points_, cal_sweep_points_;
	uint8_t reserved;
};

extern "C" {

//------------------------------------------------------------------------------
// Live state DipStick reads through pointers
//------------------------------------------------------------------------------
extern uint16_t *const dt_cal_status_ptr = &current_props._cal_status;
extern int16_t *const dt_sweep_points_ptr = &current_props._sweep_points;
extern float (*const dt_cal_data)[SWEEP_POINTS_MAX][2] =
	reinterpret_cast<float (*)[SWEEP_POINTS_MAX][2]>(current_props._cal_data);
static_assert(sizeof(complexf) == 2 * sizeof(float), "complexf must be two floats");

struct dt_current_props { uint8_t _reserved; } dt_cp;

uint8_t  operation_requested;
uint16_t last_button;
uint32_t last_button_down_ticks;

dt_config_t *dt_config(void) { return &config.dt; }

//------------------------------------------------------------------------------
// Time: milliseconds from the 40 kHz measurement timer's microsecond counter.
// Accumulated, so it does not jump when the 32-bit microsecond count wraps
// (every 71 minutes) as long as it is read at least that often.
//------------------------------------------------------------------------------
uint32_t chVTGetSystemTimeX(void) {
	static uint32_t last_us, ms, rem_us;
	uint32_t now = systemTimeCounter;
	uint32_t d = now - last_us + rem_us;
	last_us = now;
	ms += d / 1000;
	rem_us = d % 1000;
	return ms;
}
void chThdSleepMilliseconds(int ms) { delay(ms); }

//------------------------------------------------------------------------------
// Sweep
//------------------------------------------------------------------------------
uint32_t dt_sweep_start(void) { return (uint32_t) current_props.startFreqHz(); }
uint32_t dt_sweep_stop(void)  { return (uint32_t) current_props.stopFreqHz(); }
uint32_t getFrequency(int i)   { return (uint32_t) UIActions::frequencyAt(i); }
uint32_t getFrequencyStep(void) { return (uint32_t) current_props.stepFreqHz(); }
uint32_t get_sweep_frequency(int type) { return (uint32_t) UIActions::get_sweep_frequency(type); }
void set_sweep_points(int points) { UIActions::set_sweep_points(points); }
void set_sweep_frequency(int type, uint32_t f) {
	UIActions::set_sweep_frequency((SweepParameter) type, (freqHz_t) f);
}
void dt_sweep_now(uint32_t lo, uint32_t hi, uint16_t points) {
	set_sweep_points(points);
	set_sweep_frequency(ST_START, lo);
	set_sweep_frequency(ST_STOP, hi);
	dt_host_sweep_blocking();
}

//------------------------------------------------------------------------------
// Calibration slots. The range of the calibration in use is tracked here: the
// V2 keeps it implicitly (the recalled slot's sweep), DipStick asks for it.
//------------------------------------------------------------------------------
static uint32_t cal_lo, cal_hi;
static int cal_pts;
static void cal_range_from(const properties_t *p) {
	cal_lo = (uint32_t) p->startFreqHz(); cal_hi = (uint32_t) p->stopFreqHz(); cal_pts = p->_sweep_points;
}
uint32_t dt_cal_start(void) { return cal_lo; }
uint32_t dt_cal_stop(void)  { return cal_hi; }
int dt_cal_points(void)     { return cal_pts; }
} // extern "C"
void dt_host_init(void) {                                   // after the V2 has recalled slot 0
	if (current_props._cal_status & CALSTAT_APPLY) cal_range_from(&current_props);
}
extern "C" {

static uint32_t slot_checksum(const void *start, size_t len) {   // as flash.cpp
	uint32_t *p = (uint32_t*)start;
	uint32_t *tail = (uint32_t*)((uint8_t*)start + len);
	uint32_t value = 0;
	while (p < tail)
		value = ((value << 1) | (value >> 31)) + *p++;   // __ROR(value, 31)
	return value;
}
static const properties_t *slot_ptr(int id) {
	if (id < 0 || id >= SAVEAREA_MAX) return nullptr;
	const properties_t *p = (const properties_t*) SAVEAREA(id);
	if (p->magic != CONFIG_MAGIC) return nullptr;
	if (slot_checksum(p, sizeof(properties_t) - 8) != p->checksum) return nullptr;
	return p;
}

const void *get_properties(int id) {
	static dt_props_view view[SAVEAREA_MAX];
	const properties_t *p = slot_ptr(id);
	if (!p) return nullptr;
	dt_props_view &v = view[id];
	v.cal_f0 = v.f0 = (uint32_t) p->startFreqHz();
	v.cal_f1 = v.f1 = (uint32_t) p->stopFreqHz();
	v.cal_status_ = p->_cal_status;
	v.sweep_points_ = v.cal_sweep_points_ = p->_sweep_points;
	v.reserved = 0;
	return &v;
}
int load_properties(int id) {
	int r = UIActions::caldata_recall(id);
	if (r == 0) cal_range_from(&current_props);
	return r;
}
int caldata_save(int id) {
	int r = UIActions::caldata_save(id);
	if (r == 0) cal_range_from(&current_props);
	return r;
}
bool caldata_verify(int id) {
	const properties_t *p = slot_ptr(id);
	return p && memcmp(p, &current_props, sizeof(properties_t)) == 0;
}
int config_save(void) { return UIActions::config_save(); }
void cal_collect(int type) {
	if (!(current_props._cal_status & (CALSTAT_LOAD | CALSTAT_OPEN | CALSTAT_SHORT)))
		cal_range_from(&current_props);       // first part of a new calibration: its range is this sweep
	dt_host_collect_blocking(type);
}
void cal_done(void) {
	UIActions::cal_done();
	cal_range_from(&current_props);
}

//------------------------------------------------------------------------------
// Screen. spi_buffer is ili9341_spi_buffers (the linker aliases the name):
// DipStick renders a strip into all 2048 pixels, then it goes out by DMA.
//------------------------------------------------------------------------------
void lcd_bulk(int x, int y, int w, int h) {
	ili9341_spi_buffer = ili9341_spi_buffers;
	ili9341_bulk(x, y, w, h);
	ili9341_spi_wait_bulk();              // the next strip is rendered into the same memory
	ili9341_spi_buffer = ili9341_spi_buffers;
}

// MADCTL values, DipStick's numbering: 0 landscape, 3 portrait, 1 the other
// portrait, 2 landscape upside down. On the H4 (and a stock V2) landscape is
// MV; the SAA-2N panel sits 180 degrees round (FLIP), so everything turns.
static constexpr uint8_t M_MY = 0x80, M_MX = 0x40, M_MV = 0x20, M_BGR = 0x08;
void lcd_set_rotation(uint8_t r) {
	static const uint8_t rot[4] = { M_MV, M_MY, M_MX | M_MY | M_MV, M_MX };   // H4 lcd.c
	bool flip = config.ui_options & UI_OPTIONS_FLIP;
	ili9341_set_madctl(rot[(r + (flip ? 2 : 0)) & 3] | M_BGR);
}
void lcd_set_flip(bool flip) { lcd_set_rotation(flip ? 2 : 0); }
void lcd_setBrightness(int b) { (void)b; }   // the V2_2 backlight is not dimmable

//------------------------------------------------------------------------------
// Jog and touch. The V2's button timer (20 Hz, interrupt) queues events here;
// the main loop hands them to DipStick one at a time through dt_host_next_op.
// The V2 driver repeats a held jog itself (Tick events), so DipStick's own
// hold loop is not used: get_buttons reports nothing held.
//------------------------------------------------------------------------------
static UIHW::UIEvent evq[16];
static volatile uint8_t evq_w, evq_r;
} // extern "C"
void dt_host_push_event(UIHW::UIEvent e) {                 // interrupt context
	uint8_t w = evq_w, n = (w + 1) & 15;
	if (n == evq_r) return;                                 // full: drop
	evq[w] = e;
	evq_w = n;
}
extern "C" {
static uint16_t btn_status, btn_release;
static int touch_phase;                                     // 1: a press is waiting to be reported
static int touch_x, touch_y;

static bool read_touch(int *x, int *y) {                     // calibrated landscape pixels (V2 ui.cpp)
	uint16_t rx, ry;
	if (!UIHW::touchPosition(rx, ry)) return false;
	if (!config.touch_cal[2] || !config.touch_cal[3]) return false;      // not calibrated: no divide by zero
	int px = (int(rx) - config.touch_cal[0]) * 16 / config.touch_cal[2];
	int py = (int(ry) - config.touch_cal[1]) * 16 / config.touch_cal[3];
	if (config.ui_options & UI_OPTIONS_FLIP) { px = LCD_WIDTH - px; py = LCD_HEIGHT - py; }
	*x = px; *y = py;
	return true;
}

uint8_t dt_host_next_op(void) {
	while (evq_r != evq_w) {
		UIHW::UIEvent e = evq[evq_r];
		evq_r = (evq_r + 1) & 15;
		using B = UIHW::UIEventButtons; using T = UIHW::UIEventTypes;
		if (e.isJogLeft() || e.isJogRight()) {
			btn_status = e.isJogRight() ? EVT_UP_V2 : EVT_DOWN_V2;
			return 0x01;                                    // OP_LEVER
		}
		if (e.button == B::LeverCenter && e.type == T::Click) {
			btn_status = EVT_SINGLE_CLICK_V2; btn_release = EVT_SINGLE_CLICK_V2;
			return 0x01;
		}
		if (e.button == B::LeverCenter && e.type == T::LongPress) {
			btn_status = EVT_SINGLE_CLICK_V2; btn_release = EVT_DOWN_LONG_V2;
			return 0x01;
		}
		if (e.isTouchPress()) {
			if (!read_touch(&touch_x, &touch_y)) continue;      // already lifted
			touch_phase = 1;
			return 0x02;                                    // OP_TOUCH
		}
	}
	return 0;
}
uint16_t btn_check(void) { uint16_t s = btn_status; btn_status = 0; return s; }
uint16_t btn_wait_release(void) { return btn_release; }
int get_buttons(void) { return 0; }
// The H4's meaning: PRESSED / RELEASED once on the change, then DOWN while held and NONE
// while nothing touches. DT-1.13's dt_touch_wait_up() loops until NONE, so NONE must come.
static bool touch_last_down;
int touch_check(void) {
	if (touch_phase == 1) { touch_phase = 0; touch_last_down = true; return 2; }   // EVT_TOUCH_PRESSED
	int x, y;
	bool down = read_touch(&x, &y);
	if (!down && touch_last_down) { touch_last_down = false; return 3; }       // EVT_TOUCH_RELEASED
	return down ? 1 : 0;                                     // EVT_TOUCH_DOWN : EVT_TOUCH_NONE
}
void dt_touch_position(int *x, int *y) { *x = touch_x; *y = touch_y; }

// Touch calibration (the V2's two-corner routine, on DipStick's input path).
// DipStick has already turned the screen to landscape.
static bool wait_touch_raw(uint16_t *x, uint16_t *y) {
	bool got = false;
	for (;;) {                                              // a press, read while held
		while (evq_r == evq_w) {}
		UIHW::UIEvent e = evq[evq_r];
		evq_r = (evq_r + 1) & 15;
		if (e.isTouchPress()) { got = UIHW::touchPosition(*x, *y); break; }
	}
	while (UIHW::touchPosition(*x, *y)) {}                  // until lifted
	evq_r = evq_w;
	return got;
}
static void corner_screen(int cx, int cy, const char *msg, int tx, int ty) {
	ili9341_set_foreground(0xffff);
	ili9341_set_background(RGB565(0, 0, 0));
	ili9341_fill(0, 0, LCD_WIDTH, LCD_HEIGHT, 0x0000);
	int dx = cx ? -32 : 32, dy = cy ? -32 : 32;
	ili9341_line(cx, cy, cx, cy + dy);
	ili9341_line(cx, cy, cx + dx, cy);
	ili9341_drawstring(msg, tx, ty);
}
void ui_touch_cal_exec(void) {
	uint16_t x1, y1, x2, y2, t;
	evq_r = evq_w;
	do corner_screen(0, 0, "TOUCH UPPER LEFT", 10, 10);
	while (!wait_touch_raw(&x1, &y1));
	do corner_screen(LCD_WIDTH - 1, LCD_HEIGHT - 1, "TOUCH LOWER RIGHT", LCD_WIDTH - 17 * 6 - 10, LCD_HEIGHT - 20);
	while (!wait_touch_raw(&x2, &y2));
	if (config.ui_options & UI_OPTIONS_FLIP) {             // the panel is the other way round
		t = x1; x1 = x2; x2 = t;
		t = y1; y1 = y2; y2 = t;
	}
	config.touch_cal[0] = x1;
	config.touch_cal[1] = y1;
	config.touch_cal[2] = (x2 - x1) * 16 / LCD_WIDTH;
	config.touch_cal[3] = (y2 - y1) * 16 / LCD_HEIGHT;
	UIActions::config_save();
}
void dt_ui_mode_normal(void) {}
// The bootloader never touches the screen and the panel keeps its picture
// through the reset, so draw what the bootloader can't: like the stock
// firmware's DFU text, this stays up until the unit restarts. Drawn in the
// current (portrait, 320 x 480) rotation: the driver doesn't clip to LCD_WIDTH.
void ui_enter_dfu(void) {
	ili9341_spi_wait_bulk();
	ili9341_spi_buffer = ili9341_spi_buffers;
	ili9341_fill(0, 0, 320, 480, RGB565(0, 0, 0));
	ili9341_set_background(RGB565(0, 0, 0));
	ili9341_set_foreground(RGB565(255, 212, 0));            // DipStick yellow
	ili9341_drawstring_size("FIRMWARE", 16, 40, 3);
	ili9341_drawstring_size("UPDATE", 16, 78, 3);
	ili9341_set_foreground(0xffff);
	ili9341_drawstring_size("Bootloader ready.", 16, 130, 2);
	ili9341_drawstring_size("Connect USB and run", 16, 170, 2);
	ili9341_drawstring_size("bootload_firmware.py", 16, 194, 2);
	ili9341_set_foreground(RGB565(176, 176, 176));
	ili9341_drawstring_size("To cancel: switch off", 16, 250, 2);
	ili9341_drawstring_size("and on again.", 16, 274, 2);
	ili9341_spi_wait_bulk();
	UIActions::enterBootload();
}

//------------------------------------------------------------------------------
// Saved results: one flash page just below the config and save areas
//------------------------------------------------------------------------------
extern const uint32_t dt_results_addr = DT_RESULTS_BEGIN;
int flash_program_half_word_buffer(uint16_t *dst, uint16_t *src, uint32_t bytes) {
	return flash_program_data((uint32_t) dst, (uint8_t*) src, bytes) == 0 ? 0 : -1;
}

} // extern "C"
