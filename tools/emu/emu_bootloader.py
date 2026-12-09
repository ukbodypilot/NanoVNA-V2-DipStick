#!/usr/bin/env python3
"""Emulate the public V2 bootloader's entry decision with our app in flash.

Cases: magic word in RAM (as left by the app's rescue/menu reset) or not, and
jog LEFT (PB11) held or not. Reports whether the bootloader jumps to the app at
0x08004000 or stays in bootload mode. Usage: emu_bootloader.py boot.bin app.bin
"""
import struct, sys
from unicorn import *
from unicorn.arm_const import *

boot, app = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
FLASH, APP, RAM, GPIOB = 0x08000000, 0x08004000, 0x20000000, 0x40010C00
MAGIC_ADDR, MAGIC = RAM + 48 * 1024 - 4, 0xDEADBABE

def run(magic, left):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    uc.mem_map(FLASH, 256 * 1024); uc.mem_map(RAM, 64 * 1024)
    uc.mem_map(0x40000000, 0x30000); uc.mem_map(0xE0000000, 0x100000)
    uc.mem_map(0x50000000, 0x100000)  # USB OTG FS block
    uc.mem_write(FLASH, boot); uc.mem_write(APP, app)
    if magic: uc.mem_write(MAGIC_ADDR, struct.pack('<I', MAGIC))
    st = {'jumped': None, 'steps': 0, 'max_pc': 0}
    def rd(uc, a, addr, size, v, _):
        if addr == GPIOB + 0x08:
            uc.mem_write(addr, struct.pack('<I', 0xFFFF & ~((1 << 11) if left else 0)))
        elif 0x40021000 <= addr < 0x40021400:   # RCC: report every "ready" flag set
            uc.mem_write(addr, b'\xff\xff\xff\xff')
    def code(uc, addr, size, _):
        st['steps'] += 1
        if addr >= APP and st['jumped'] is None:
            st['jumped'] = addr; uc.emu_stop()
    uc.hook_add(UC_HOOK_MEM_READ, rd, begin=0x40000000, end=0x4002FFFF)
    uc.hook_add(UC_HOOK_CODE, code, begin=FLASH, end=FLASH + 256 * 1024)
    sp, pc = struct.unpack('<II', boot[:8])
    uc.reg_write(UC_ARM_REG_SP, sp)
    err = None
    try: uc.emu_start(pc | 1, 0, timeout=10_000_000, count=3_000_000)
    except UcError as e: err = f'{e} @ {uc.reg_read(UC_ARM_REG_PC):#x}'
    app_reset = struct.unpack_from('<I', app, 4)[0]
    if st['jumped']:
        verdict = 'JUMPED to app' + (' reset_handler' if st['jumped'] == app_reset & ~1 else f' at {st["jumped"]:#x}')
    else:
        verdict = 'stayed in BOOTLOADER'
    print(f"magic={'yes' if magic else 'no ':3s} left={'held' if left else 'up  '} -> {verdict}"
          f" (steps={st['steps']}{', ' + err if err else ''})")

for magic in (False, True):
    for left in (False, True):
        run(magic, left)
