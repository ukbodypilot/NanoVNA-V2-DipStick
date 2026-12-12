#!/usr/bin/env python3
"""Run the DipStick UI of a V2_2 DT image in Unicorn and save its screens as PNGs.

Executes the real firmware code: the startup .data copy, the C++ constructors,
then dt_ui_start(), dt_ui_draw() and the input path (dt_host_push_event +
dt_host_input) with scripted jog/touch events. Only hardware-facing functions
are replaced: lcd_bulk (captured into a framebuffer), ili9341_set_madctl
(recorded), flash saves, sweep/calibration waits, delay, touch reads.

Usage: emu_dt.py binary.bin binary.elf outdir [script]
script: comma list of steps: R L C LONG (jog right/left/click/long press),
        T:x:y (touch, landscape x,y), P:x:y (touch, portrait x,y), SWEEP (a sweep finished), SHOT:name,
        NATIVE:en or NATIVE:zh (DFU and all touch calibration screens; no actual reset)
"""
import os, struct, subprocess, sys
from unicorn import *
from unicorn.arm_const import *
from PIL import Image

img_path, elf, outdir = sys.argv[1:4]
script = sys.argv[4] if len(sys.argv) > 4 else "SHOT:start,R,SHOT:r1,C,SHOT:c1,LONG,SHOT:back"
os.makedirs(outdir, exist_ok=True)

syms = {}
for line in subprocess.run(['arm-none-eabi-nm', '-C', elf], capture_output=True, text=True).stdout.splitlines():
    p = line.split(' ', 2)
    if len(p) == 3:
        name = p[2].split('(')[0] if '(' in p[2] and not p[2].startswith('(') else p[2]
        syms.setdefault(name, int(p[0], 16))
        syms.setdefault(p[2], int(p[0], 16))
def S(n): return syms[n]

FLASH, APP, RAM = 0x08000000, 0x08004000, 0x20000000
RET = 0x08000100                      # return trap (bootloader area, never executed)
code = open(img_path, 'rb').read()
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
uc.mem_map(FLASH, 256 * 1024)
uc.mem_write(FLASH, b'\xff' * 256 * 1024)          # erased flash: no saved slots or config
uc.mem_map(RAM, 64 * 1024)
uc.mem_map(0x40000000, 0x30000)
uc.mem_map(0xE0000000, 0x100000)
uc.mem_write(APP, code)
# startup: .data copy (bss is already zero)
d0, d1, la = S('_data'), S('_edata'), S('_data_loadaddr')
uc.mem_write(d0, bytes(uc.mem_read(la, d1 - d0)))

state = {'madctl': [], 'touch': None, 'bulks': 0, 'steps': 0,
         'saved_dt': None, 'config_saves': 0}
dt_cfg_address = None
fb = Image.new('RGB', (480, 480), (255, 0, 255))
extent = [0, 0]

def ret(uc, val=None):
    if val is not None: uc.reg_write(UC_ARM_REG_R0, val & 0xffffffff)
    uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

def h_lcd_bulk(uc, addr, size, _):
    x, y, w, h = [uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
    x, y = (x ^ 0x80000000) - 0x80000000 if x & 0x80000000 else x, y
    assert 0 < w * h <= 2048, (x, y, w, h)
    raw = bytes(uc.mem_read(S('ili9341_spi_buffers'), w * h * 2))
    for i in range(w * h):
        v = (raw[2 * i] << 8) | raw[2 * i + 1]          # buffer is byte-swapped RGB565
        px, py = x + i % w, y + i // w
        if 0 <= px < 480 and 0 <= py < 480:
            fb.putpixel((px, py), (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31))
    extent[0] = max(extent[0], x + w); extent[1] = max(extent[1], y + h)
    state['bulks'] += 1
    ret(uc)

def h_madctl(uc, addr, size, _):
    state['madctl'].append(uc.reg_read(UC_ARM_REG_R0) & 0xff); ret(uc)

def h_touch(uc, addr, size, _):
    t = state['touch']
    if t is None: ret(uc, 0); return
    rx, ry = t
    uc.mem_write(uc.reg_read(UC_ARM_REG_R0), struct.pack('<H', rx))
    uc.mem_write(uc.reg_read(UC_ARM_REG_R1), struct.pack('<H', ry))
    state['touch'] = None                                  # one read while held, then lifted
    ret(uc, 1)

def native_size():
    return (480, 320) if state['madctl'][-1] & 0x20 else (320, 480)

def native_bounds(x, y, w, h):
    width, height = native_size()
    assert 0 <= x and 0 <= y and x+w <= width and y+h <= height, (x,y,w,h,width,height)

def swap_native_buffer():
    if state.get('native'):
        p = S('ili9341_spi_buffer')
        base = S('ili9341_spi_buffers')
        ptr = struct.unpack('<I', uc.mem_read(p, 4))[0]
        assert ptr in (base, base+2048), hex(ptr)
        uc.mem_write(p, struct.pack('<I', base+2048 if ptr == base else base))

def h_ili_bulk(uc, addr, size, _):
    # the V2 driver's own path (text drawn by the host, e.g. the firmware-update screen):
    # same as lcd_bulk, but the pixels are wherever ili9341_spi_buffer points
    x, y, w, h = [uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
    assert 0 < w * h <= 2048, (x, y, w, h)
    if state.get('native'):
        native_bounds(x, y, w, h)
        assert w*h <= 1024, (w,h)
    buf = struct.unpack('<I', bytes(uc.mem_read(S('ili9341_spi_buffer'), 4)))[0]
    raw = bytes(uc.mem_read(buf, w * h * 2))
    for i in range(w * h):
        v = (raw[2 * i] << 8) | raw[2 * i + 1]
        px, py = x + i % w, y + i // w
        if 0 <= px < 480 and 0 <= py < 480:
            fb.putpixel((px, py), (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31))
    state['bulks'] += 1
    swap_native_buffer()
    ret(uc)

def h_ili_fill(uc, addr, size, _):
    x, y, w, h = [uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
    if state.get('native'):
        native_bounds(x, y, w, h)
    c = struct.unpack('<I', bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_SP), 4)))[0] & 0xffff
    v = ((c & 0xff) << 8) | (c >> 8)                       # RGB565() colours are byte-swapped
    rgb = (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31)
    fb.paste(rgb, (max(x, 0), max(y, 0), min(x + w, 480), min(y + h, 480)))
    swap_native_buffer()
    ret(uc)

hooks = {
    'lcd_bulk': h_lcd_bulk,
    'ili9341_bulk': h_ili_bulk,
    'ili9341_fill': h_ili_fill,
    'ili9341_set_madctl': h_madctl,
    'UIHW::touchPosition': h_touch,
}
for n in ['config_save', 'UIActions::config_save', 'UIActions::caldata_save', 'UIActions::set_sweep_frequency',
          'UIActions::set_sweep_points', 'dt_host_sweep_blocking', 'dt_host_collect_blocking', 'delay',
          'UIActions::enterBootload']:
    if n in syms: hooks[n] = lambda uc, a, s, _: ret(uc, 0)
    else: print('no symbol', n)
# Save the five DipStick config bytes when the real firmware requests a save.
# This replaces flash writes but checks that a language toggle actually invokes them.
def h_config_save(uc, addr, size, _):
    if dt_cfg_address is not None:
        state['saved_dt'] = bytes(uc.mem_read(dt_cfg_address, 5))
        state['config_saves'] += 1
    ret(uc, 0)

if 'config_save' in syms:
    hooks['config_save'] = h_config_save
for n, fn in hooks.items():
    a = S(n) & ~1
    uc.hook_add(UC_HOOK_CODE, fn, begin=a, end=a)
# ili9341_spi_wait_bulk is a small_function the board code binds at init (not run here):
# bind it (on entry to ui_enter_dfu, the only caller here) to a 'bx lr' stub in RAM above the real 48 KB (object -> vtable -> call)
STUB = RAM + 0xF000
uc.mem_write(STUB, struct.pack('<H', 0x4770))                       # bx lr
uc.mem_write(STUB + 0x10, struct.pack('<I', STUB | 1))              # vtable[0] = call()
def h_bind_wait(uc, addr, size, _):                                  # after the constructors reset it
    uc.mem_write(S('ili9341_spi_wait_bulk'), struct.pack('<I', STUB + 0x10))
uc.hook_add(UC_HOOK_CODE, h_bind_wait, begin=S('ui_enter_dfu') & ~1, end=S('ui_enter_dfu') & ~1)

def on_bad(uc, access, addr, size, value, _):
    print(f'BAD MEMORY access={access} addr={addr:#x} pc={uc.reg_read(UC_ARM_REG_PC):#x} lr={uc.reg_read(UC_ARM_REG_LR):#x} r0={uc.reg_read(UC_ARM_REG_R0):#x}')
    return False
uc.hook_add(UC_HOOK_MEM_INVALID, on_bad)

def call(fn, *args, limit=60_000_000):
    a = fn if isinstance(fn, int) else S(fn)
    regs = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
    for r, v in zip(regs, args): uc.reg_write(r, v & 0xffffffff)
    uc.reg_write(UC_ARM_REG_SP, 0x2000BF00)
    uc.reg_write(UC_ARM_REG_LR, RET | 1)
    uc.emu_start(a | 1, RET, count=limit)
    pc = uc.reg_read(UC_ARM_REG_PC)
    if pc != RET:
        raise SystemExit(f'{fn}: did not return (pc={pc:#x}): stuck or ran past the step limit')
    return uc.reg_read(UC_ARM_REG_R0)

# C++ constructors, as the reset handler runs them
ia, ie = S('__init_array_start'), S('__init_array_end')
for p in range(ia, ie, 4):
    f = struct.unpack('<I', uc.mem_read(p, 4))[0]
    if f not in (0, 0xffffffff): call(f & ~1)
# Native LCD paths also run outside DFU; bind the hardware wait after init.
h_bind_wait(uc, 0, 0, None)

def shot(name):
    w, h = extent if extent[0] else (480, 480)
    fb.crop((0, 0, w, h)).save(os.path.join(outdir, name + '.png'))
    print(f'{name}: {w}x{h}  madctl={[hex(m) for m in state["madctl"]]}  strips={state["bulks"]}')

def native_shot(name):
    w, h = native_size()
    fb.crop((0, 0, w, h)).save(os.path.join(outdir, name + '.png'))

def native_screens(lang):
    # The actual drawing and calibration state machine run on ARM. Replace
    # only blocking raw touch acquisition with deterministic missed crosses,
    # then cancel on retry, so no calibration data is written.
    call('dt_lang_set', int(lang == 'zh'))
    state['native'] = True
    call('ui_enter_dfu')
    native_shot('dfu-' + lang)
    call('lcd_set_rotation', 0)
    sequence = [('touch-1', (1000,1000)), ('touch-2', (1100,1000)),
                ('touch-3', (1100,1100)), ('touch-retry', None)]
    def raw_wait(uc, addr, size, _):
        name, point = sequence.pop(0)
        native_shot(name + '-' + lang)
        if point is not None:
            uc.mem_write(uc.reg_read(UC_ARM_REG_R0), struct.pack('<ii', *point))
        ret(uc, int(point is not None))
    a = S('wait_touch_raw') & ~1
    hook = uc.hook_add(UC_HOOK_CODE, raw_wait, begin=a, end=a)
    try:
        call('ui_touch_cal_exec')
        assert not sequence, sequence
    finally:
        uc.hook_del(hook)
        state['native'] = False
    call('lcd_set_rotation', 1)

EV = {'R': (3, 1), 'L': (2, 1), 'C': (4, 3), 'LONG': (4, 5)}
def event(btn, typ):
    call(S('dt_host_push_event(UIHW::UIEvent)'), btn | (typ << 8))
    call('dt_host_input')

def raw_for(lx, ly):                    # inverse of read_touch, with the defaults (FLIP on)
    cal = struct.unpack('<4h', uc.mem_read(S('config') + 20, 8))   # config_t.touch_cal
    px, py = 480 - lx, 320 - ly                                      # build default: FLIP on
    return int(px * cal[2] / 16 + cal[0]), int(py * cal[3] / 16 + cal[1])

dt_cfg_address = call('dt_config')
call('dt_ui_start')
call('dt_ui_draw', 0)  # startup schedules, rather than immediately paints, the main menu
for step in script.split(','):
    if step.startswith('ASSERT_LANG:'):
        expected = int(step.split(':')[1])
        assert call('dt_lang_zh') == expected, (step, 'language mismatch')
        # The accessor is dead-stripped in release firmware; inspect the actual renderer state.
        assert struct.unpack('<i', uc.mem_read(S('overflow'), 4))[0] == 0, (step, 'display list overflow')
        print(step, 'passed')
    elif step.startswith('ASSERT_SAVED:'):
        expected = 0x5a if int(step.split(':')[1]) else 0
        assert state['saved_dt'] is not None and state['saved_dt'][4] == expected, (step, state['saved_dt'])
        print(step, 'passed')
    elif step == 'RESTART':
        # Simulate a fresh runtime language variable and restore the saved config.
        assert state['saved_dt'] is not None
        call('dt_lang_set', 0)
        uc.mem_write(dt_cfg_address, bytes(5))
        uc.mem_write(dt_cfg_address, state['saved_dt'])
        call('dt_ui_start')
        call('dt_ui_draw', 0)
    elif step.startswith('NATIVE:'): native_screens(step.split(':')[1])
    elif step.startswith('SHOT:'): shot(step[5:])
    elif step == 'SWEEP': call('dt_ui_draw', 1)
    elif step.startswith(('T:', 'P:')):
        k, x, y = step.split(':')
        x, y = int(x), int(y)
        if k == 'P':                                       # portrait -> landscape, as dt_touch_to_portrait inverts it
            alt = state['madctl'] and state['madctl'][-1] & 0x40   # MX: DipStick's alternative portrait
            x, y = (479 - y, x) if alt else (y, 319 - x)
        state['touch'] = raw_for(x, y)                     # landscape coordinates, as the panel reports
        call(S('dt_host_push_event(UIHW::UIEvent)'), 1 | (1 << 8))
        call('dt_host_input')
    else:
        event(*EV[step])
print('ok')
