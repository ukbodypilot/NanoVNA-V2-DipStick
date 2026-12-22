#!/usr/bin/env python3
"""Run the whole Plus4 image from reset, with a stand-in for NanoRFE's measurement code.

On the V2 Plus4 the first 32 KB of flash hold NanoRFE's closed bootloader and
measurement code, called at 0x08000150. Here that code is replaced by a fake
which answers the calls the app makes and sends back sweeps of a simulated
antenna through a simulated (imperfect) test port. TIM2 interrupts are
delivered, TIM1 ones are not. Drawing goes to a framebuffer.

The script presses the jog, so a run goes through the real main loop, the real
calibration wizard and the real analysis. Every wait for a full sweep is
checked: it must not return before all points of that sweep have arrived.

This says nothing about the real hardware or NanoRFE's real code.

Usage: emu_plus4.py binary.bin binary.elf outdir [script]
script: comma list of R L C LONG (jog), WAIT:ms, SHOT:name, DUT:ant|open,
        REBOOT (power off and on), LEAK:re:im (the port's own leakage: what a
        LOAD reads before calibration), PARTS:xyz (what is really screwed on when
        the wizard asks for the OPEN, SHORT and LOAD, for example PARTS:LSL = a
        LOAD in place of the OPEN), WARN:n (stop unless the wizard shows warning n,
        0 = none)
"""
import cmath, os, struct, sys
import elfinfo
from unicorn import *
from unicorn.arm_const import *
from PIL import Image

img, elf, outdir = sys.argv[1:4]
script = sys.argv[4] if len(sys.argv) > 4 else 'WAIT:300,SHOT:menu'
os.makedirs(outdir, exist_ok=True)
syms = elfinfo.symbols(elf)
layout = elfinfo.Layouts(elf)
FLASH, APP, RAM, SYSCALL, RET = 0x08000000, 0x08008000, 0x20000000, 0x08000150, 0x08000100
assert syms['vector_table'] == APP, 'not a Plus4 image'
SLICE, SLICE_US = 12000, 500              # instructions per slice of simulated time: a slow CPU (24 MIPS)
POINTS_PER_SLICE = 1                      # and fast sweeps (2000 points/s): the hard case, so points get dropped

uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
uc.mem_map(FLASH, 256 * 1024); uc.mem_write(FLASH, b'\xff' * 256 * 1024)
uc.mem_map(RAM, 64 * 1024)
uc.mem_map(0x1ffff000, 0x1000)            # device ID
uc.mem_map(0x40000000, 0x30000); uc.mem_map(0xE0000000, 0x100000)
uc.mem_write(APP, open(img, 'rb').read())
uc.mem_write(0x1ffff7e0, struct.pack('<H', 256))
uc.mem_write(SYSCALL, struct.pack('<H', 0x4770)); uc.mem_write(RET, struct.pack('<H', 0xe7fe))

st = {'us': 0, 'tim2': 0, 'sweep': None, 'idx': 0, 'emit': None, 'ops': {}, 'dut': 'ant', 'cal': None,
      'waits': [], 'seen': None, 'collects': 0, 'bulks': 0, 'erased': set(), 'written': set(), 'madctl': [],
      'leak': 0.08 + 0.05j, 'parts': 'OSL'}
fb = Image.new('RGB', (320, 480), (255, 0, 255))
def reg(n): return uc.reg_read(getattr(sys.modules['unicorn.arm_const'], 'UC_ARM_REG_' + n))
def ret(val=None):
    if val is not None: uc.reg_write(UC_ARM_REG_R0, val & 0xffffffff)
    uc.reg_write(UC_ARM_REG_PC, reg('LR'))
def rd(a, f): return struct.unpack('<' + f, uc.mem_read(a, struct.calcsize('<' + f)))

# --- the fake measurement code -------------------------------------------------
def gamma(f):                             # what is screwed onto PORT 1
    which = st['cal'] if st['cal'] is not None else st['dut']
    if which in (0, 1, 2):                                             # CAL_LOAD, CAL_OPEN, CAL_SHORT
        return {'L': 0j, 'O': 1 + 0j, 'S': -1 + 0j}[st['parts'][(2, 0, 1)[which]]]
    if which == 'open': return 1 + 0j
    z = 50 + 1j * 500 * (f / 14.1e6 - 14.1e6 / f)                      # resonant at 14.1 MHz, 50 ohm
    return (z - 50) / (z + 50)
def raw(f):                               # the port's own errors, which calibration must remove
    e00, e11, e10 = st['leak'], 0.1 - 0.07j, 0.9 * cmath.exp(-1j * (0.4 + f / 60e6))
    g = gamma(f); return e00 + e10 * g / (1 - e11 * g)
def h_syscall(uc, addr, size, _):
    op, a = reg('R0'), reg('R1'); st['ops'][op] = st['ops'].get(op, 0) + 1
    if op == 1: st['emit'] = rd(a, '4I')[3]
    elif op == 3:
        start, step, n, dppf = rd(a, 'qqii'); st['sweep'], st['idx'] = (start, step, n), 0
    elif op == 4: uc.mem_write(a, struct.pack('<4f', 1, 2, 4, 8)[:4 * 4])
    elif op not in (2, 5): raise SystemExit(f'unexpected call {op}')
    ret(0)
uc.hook_add(UC_HOOK_CODE, h_syscall, begin=SYSCALL, end=SYSCALL)

# --- peripherals and drawing ----------------------------------------------------
def on_read(uc, access, addr, size, value, _):
    if 0x40021000 <= addr < 0x40021400: uc.mem_write(addr & ~3, b'\xff' * 4)                  # RCC: ready
    elif addr & ~3 in (0x40012408, 0x40012808): uc.mem_write(addr & ~3, b'\0' * 4)            # ADC: calibrated
    elif addr & 0xfffff3ff == 0x40010008: uc.mem_write(addr & ~3, b'\xff' * 4)                # GPIO: nothing pressed
    elif addr & ~3 in (0x40013008, 0x40003808, 0x40003c08): uc.mem_write(addr & ~3, struct.pack('<I', 3))   # SPI: ready
    elif addr & ~3 == 0x4002200c: uc.mem_write(0x4002200c, struct.pack('<I', 0x20))            # flash: done
    elif addr & ~3 == 0x40022010: uc.mem_write(0x40022010, struct.pack('<I', rd(0x40022010, 'I')[0] & ~0x40))   # STRT clears itself
    elif addr & ~3 == 0x40020000: uc.mem_write(addr & ~3, b'\xff' * 4)                         # DMA: finished
    elif addr & ~3 == 0x40000024: uc.mem_write(0x40000024, struct.pack('<I', st['tim2']))
uc.hook_add(UC_HOOK_MEM_READ, on_read, begin=0x40000000, end=0x4002FFFF)
def h_bulk(uc, addr, size, which):
    x, y, w, h = [(v ^ 0x80000000) - 0x80000000 for v in (reg('R0'), reg('R1'), reg('R2'), reg('R3'))]
    buf = syms['ili9341_spi_buffers'] if which else rd(syms['ili9341_spi_buffer'], 'I')[0]
    d = uc.mem_read(buf, w * h * 2)
    for i in range(w * h):
        v = (d[2 * i] << 8) | d[2 * i + 1]; px, py = x + i % w, y + i // w
        if 0 <= px < 320 and 0 <= py < 480: fb.putpixel((px, py), ((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31))
    st['bulks'] += 1; ret()
def h_madctl(uc, addr, size, _): st['madctl'].append(reg('R0') & 0xff); ret()
def stub(name, fn, data=None):
    if name not in syms: raise SystemExit(f'no symbol {name}')
    a = syms[name] & ~1; uc.hook_add(UC_HOOK_CODE, fn, data, begin=a, end=a)
stub('lcd_bulk', h_bulk, True); stub('ili9341_bulk', h_bulk, False); stub('ili9341_set_madctl', h_madctl)
for n in ('ili9341_init', 'ili9341_fill', 'UIHW::touchPosition'): stub(n, lambda uc, a, s, _: ret(0))

# --- flash: 2 KB pages, and nothing may touch NanoRFE's 32 KB or the app itself --------
APP_END = APP + len(open(img, 'rb').read())
def flash_guard(a, what):
    if a < APP_END: raise SystemExit(f'BAD: {what} at {a:#x}, inside NanoRFE\'s code or the app')
def on_flash_cr(uc, access, addr, size, value, _):
    if value & 0x42 == 0x42:
        a = rd(0x40022014, 'I')[0] & ~2047; flash_guard(a, 'erase'); uc.mem_write(a, b'\xff' * 2048); st['erased'].add(a)
def on_flash_wr(uc, access, addr, size, value, _): flash_guard(addr, 'write'); st['written'].add(addr & ~2047)
uc.hook_add(UC_HOOK_MEM_WRITE, on_flash_cr, begin=0x40022010, end=0x40022013)
uc.hook_add(UC_HOOK_MEM_WRITE, on_flash_wr, begin=FLASH, end=FLASH + 256 * 1024 - 1)
# delay loops are skipped (the time is not simulated)
stub('mculib::delayMicroseconds', lambda uc, a, s, _: ret())

# --- checks -----------------------------------------------------------------------
def h_wait(uc, addr, size, _): st['seen'] = []; st['back'] = reg('LR') & ~1
stub('dt_host_sweep_blocking', h_wait)
def h_collect(uc, addr, size, _):
    st['cal'] = reg('R0'); st['collects'] += 1; st['cal_seen'] = []; st['cal_t'] = st['us']; st['cback'] = reg('LR') & ~1
stub('dt_host_collect_blocking', h_collect)
def on_code(uc, addr, size, _):
    if st['seen'] is not None and addr == st['back']:
        n = st['sweep'][2]; s = st['seen']; st['seen'] = None
        st['waits'].append((len(set(s)), n))
    if st['cal'] is not None and addr == st['cback']:
        n = st['sweep'][2]; print(f"  measured part {st['cal']} (0 LOAD, 1 OPEN, 2 SHORT): {len(set(st['cal_seen']))} of {n} points, {(st['us'] - st['cal_t']) // 1000} ms")
        st['cal_ok'] = st.get('cal_ok', True) and len(set(st['cal_seen'])) == n; st['cal'] = None
uc.hook_add(UC_HOOK_BLOCK, on_code, begin=APP, end=APP + 0x28000)
def on_bad(uc, access, addr, size, value, _):
    print(f'BAD MEMORY addr={addr:#x} pc={reg("PC"):#x} lr={reg("LR"):#x}'); return False
uc.hook_add(UC_HOOK_MEM_INVALID, on_bad)

# --- run ---------------------------------------------------------------------------
def interrupt(fn, r=(), stack=b''):
    c = uc.context_save(); sp = ((reg('SP') - 128 - len(stack)) & ~7)
    uc.mem_write(sp, stack) if stack else None
    for i, v in enumerate(r): uc.reg_write((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)[i], v & 0xffffffff)
    uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, RET | 1)
    uc.emu_start(fn | 1, RET, count=2_000_000)
    assert reg('PC') & ~1 == RET, f'interrupt did not return, pc={reg("PC"):#x}'
    uc.context_restore(c)
def point():
    start, step, n = st['sweep']; i = st['idx']; st['idx'] = (i + 1) % n
    f = start + i * step; ref = 0.7 + 0.2j; s11, s21 = raw(f) * ref, 0.001 * ref
    v = struct.pack('<6f', s11.real, s11.imag, ref.real, ref.imag, s21.real, s21.imag)
    interrupt(st['emit'] & ~1, (i, 0, f & 0xffffffff, f >> 32), v + struct.pack('<II', 0, 0))
    if st['seen'] is not None: st['seen'].append(i)
    if st['cal'] is not None: st['cal_seen'].append(i)
pc = {'v': rd(APP, 'II')[1]}
uc.reg_write(UC_ARM_REG_SP, rd(APP, 'II')[0])
def reboot():                             # power off and on: only the flash survives
    uc.mem_write(RAM, b'\0' * 64 * 1024); st.update(sweep=None, emit=None, idx=0, tim2=0, us=0)
    uc.mem_write(0x40000000, b'\0' * 0x30000)
    uc.reg_write(UC_ARM_REG_SP, rd(APP, 'II')[0]); pc['v'] = rd(APP, 'II')[1]
def step(ms):
    end = st['us'] + ms * 1000
    while st['us'] < end:
        uc.emu_start(pc['v'] | 1, 0, count=SLICE); pc['v'] = reg('PC')
        st['us'] += SLICE_US; st['tim2'] += SLICE_US
        if reg('PRIMASK') & 1: continue
        if st['tim2'] >= 50000:
            st['tim2'] -= 50000
            if rd(0x4000000c, 'I')[0] & 1: interrupt(syms['tim2_isr'] & ~1)
        if st['emit'] and st['sweep']:
            for _ in range(POINTS_PER_SLICE): point()
EV = {'R': (3, 1), 'L': (2, 1), 'C': (4, 3), 'LONG': (4, 5)}
for s in script.split(','):
    k, _, v = s.partition(':')
    if k == 'WAIT': step(int(v))
    elif k == 'SHOT': fb.save(os.path.join(outdir, v + '.png')); print(f'{v}: t={st["us"] // 1000} ms sweep={st["sweep"]} strips={st["bulks"]}')
    elif k == 'REBOOT': reboot()
    elif k == 'DUT': st['dut'] = v
    elif k == 'LEAK': st['leak'] = complex(*map(float, v.split(':')))
    elif k == 'PARTS': st['parts'] = v
    elif k == 'WARN':
        w = uc.mem_read(syms['M'] + layout.offset('dt_model_t', 'cal_warn'), 1)[0]
        print(f'  calibration warning {w}')
        if w != int(v): print(f'BAD: calibration warning {w}, expected {v}'); sys.exit(1)
    else: interrupt(syms['dt_host_push_event'] & ~1, (EV[k][0] | EV[k][1] << 8,)); step(400)
short = [w for w in st['waits'] if w[0] != w[1]]
clock = rd(syms['systemTimeCounter'], 'I')[0]
print(f"calls into NanoRFE's code: {st['ops']}")
pages = lambda p: f'{min(p):#x}-{max(p) + 2047:#x}' if p else 'none'
print(f"flash: erased {pages(st['erased'])}, written {pages(st['written'])}")
print(f"clock: {clock // 1000} ms after {st['us'] // 1000} ms, waits for a full sweep: {len(st['waits'])}, returned early: {len(short)} {short[:5]}")
print(f'stopped at pc={pc["v"]:#x} lr={reg("LR"):#x}')
ok = not short and st.get('cal_ok', True) and clock > 0
print('ok' if ok else 'BAD'); sys.exit(not ok)
