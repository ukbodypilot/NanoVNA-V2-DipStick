#!/usr/bin/env python3
"""Run the real touch calibration of a V2_2 DT image against simulated touch panels.

Each panel reports garbage on the read that overlaps the lift, as a resistive
panel may. After the calibration, taps all over the screen go through the
firmware's own touch path; the worst error is printed in pixels.

The panel size is the one the firmware draws (emu_dt.py finds it), and the
crosses are where dt_host.cpp puts them: TOUCH_INSET (40, or 28 on the 2.8")
pixels in from the corners of the landscape panel.

Usage: emu_touchcal.py binary.bin binary.elf
"""
import contextlib, io, os, random, runpy, struct, sys, tempfile
from unicorn import *
from unicorn.arm_const import *
here = os.path.dirname(os.path.abspath(__file__))
image, elf = sys.argv[1:3]

def run(mirror, swap, garbage=True, bounce=False, short=False, miss=False, cancel=False, end='high', jog='R', left=False, rev=False, first=None, dead=False, mx=False, my=False, span=1.0):
    rnd = random.Random(1)
    sys.argv = ['emu_dt.py', image, elf, tempfile.gettempdir(), 'SWEEP']
    with contextlib.redirect_stdout(io.StringIO()):
        g = runpy.run_path(os.path.join(here, 'emu_dt.py'))
    uc, S, call, state = g['uc'], g['S'], g['call'], g['state']
    LW, LH = g['LW'], g['LH']                           # landscape panel, as the touch panel reports
    # The 2.8" build has dt_first_start, but it returns at once there. Not the text alone, as in
    # DipStick's copy: the Plus4 has the set-up without it, and these cases must run there.
    if first and LW < 480 and b'the right way up' not in open(image, 'rb').read(): return None
    def raw(lx, ly):
        x, y = lx / LW, ly / LH
        if mirror: x, y = 1 - x, 1 - y
        if mx: x = 1 - x
        if my: y = 1 - y
        r = (int(150 + 1830 * span * x), 117 if dead else int(130 + 1820 * span * y))
        return (r[1], r[0]) if swap else r
    three = b'Touch the cross' in open(image, 'rb').read()   # older builds: two marks, in the corners
    I = 40 if LW >= 480 else 28                          # TOUCH_INSET in dt/dt_host.cpp: change both together
    marks = [(I, I), (LW - I, I), (LW - I, LH - I)] if three else [(0, 0), (LW - 1, LH - 1)]
    plan = list(marks)
    if miss and three: plan = [(I, I), (LW // 2, LH // 2 - 10), (LW - I, LH - I)] + plan
    if bounce: plan = [q for m in plan for q in (m, ('bounce', m))]
    if short: plan = [('short', (200, 200))] + plan
    asks = b'the right way up' in open(image, 'rb').read()     # then: touch the text that can be read
    edge = {'high': [(LW - 60, LH // 2)], 'low': [(60, LH // 2)], 'skip': ['cancel'],
            'middle, then low': [(LW // 2, LH // 2), (60, LH // 3)]}[end]
    jogs = b'UP:' in open(image, 'rb').read()                  # then: push the jog up
    if asks: plan += edge
    if jogs: plan += ['cancel'] if jog == 'skip' else [('jog', jog)] * 3       # held: it repeats
    if cancel: plan = ['cancel']
    t = {'reads': 0, 'pt': None, 'lift': False}

    def touch(uc, addr, size, _):                       # replaces UIHW::touchPosition
        px, py = uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1)
        val = 0
        if t['reads'] > 0:
            t['reads'] -= 1; val = 1
            x, y = t['pt']; x += rnd.randint(-6, 6); y += rnd.randint(-6, 6)
            uc.mem_write(px, struct.pack('<H', x)); uc.mem_write(py, struct.pack('<H', y))
            t['lift'] = t['reads'] == 0
        elif t['lift']:                                  # read overlapped the lift: written, then "not touching"
            t['lift'] = False
            if garbage:
                uc.mem_write(px, struct.pack('<H', rnd.choice([0, 4095]))); uc.mem_write(py, struct.pack('<H', rnd.choice([0, 4095])))
        uc.reg_write(UC_ARM_REG_R0, val); uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    state['touch'] = None
    tp = S('UIHW::touchPosition') & ~1
    # same address as emu_dt's hook: emu_dt's returns first unless replaced, so patch its function through the dict
    g['h_touch'].__code__ = (lambda uc, addr, size, _: touch_ref[0](uc, addr, size, _)).__code__
    g['h_touch'].__globals__['touch_ref'] = [touch]

    evq, w, r = S('evq'), S('evq_w'), S('evq_r')
    def push(btn, typ):
        i = uc.mem_read(w, 1)[0]
        uc.mem_write(evq + 2 * i, bytes([btn, typ])); uc.mem_write(w, bytes([(i + 1) & 15]))
    armed = {'n': 0}
    def shot(n):
        d = os.environ.get('SHOT_DIR')
        if d: g['fb'].crop((0, 0, LW, LH) if n == 'turn' else (0, 0, LH, LW)).save(os.path.join(d, n + '_question.png'))
    def on_wait(uc, access, addr, size, value, _):       # the firmware polls the event queue
        armed['n'] += 1
        if uc.mem_read(w, 1) != uc.mem_read(r, 1) or armed['n'] < 4 or t['reads']: return
        armed['n'] = 0
        if not plan: return
        q = plan.pop(0)
        if q == 'cancel': shot('jog' if not plan else 'turn'); push(4, 3); return
        if q[0] == 'jog': shot('jog'); push({'R': 3, 'L': 2}[q[1]], 1); return
        if not [p for p in plan if p != 'cancel' and p[0] != 'jog']: shot('turn')
        n = 40
        if q[0] == 'short': n, q = 3, q[1]
        elif q[0] == 'bounce': return                    # delivered during the lift, below
        t['pt'], t['reads'] = raw(*q), n
        push(1, 1)
        if plan and plan[0][0] == 'bounce':
            plan.pop(0); push(1, 1)                      # a second press event for the same touch
    h1 = uc.hook_add(UC_HOOK_MEM_READ, on_wait, begin=w, end=w)
    tc = S('systemTimeCounter')
    def tick(uc, access, addr, size, value, _):
        v = struct.unpack('<I', uc.mem_read(tc, 4))[0]; uc.mem_write(tc, struct.pack('<I', (v + 500) & 0xffffffff))
    cnt = {'v': 0}
    def tick2(uc, access, addr, size, value, _):        # Plus4: 50 ms ticks plus TIM2's count
        cnt['v'] += 500
        if cnt['v'] >= 50000:
            cnt['v'] -= 50000
            v = struct.unpack('<I', uc.mem_read(tc, 4))[0]; uc.mem_write(tc, struct.pack('<I', (v + 50000) & 0xffffffff))
        uc.mem_write(0x40000024, struct.pack('<I', cnt['v']))
    h2 = (uc.hook_add(UC_HOOK_MEM_READ, tick2, begin=0x40000024, end=0x40000027) if g['APP'] == 0x08008000
          else uc.hook_add(UC_HOOK_MEM_READ, tick, begin=tc, end=tc + 3))
    before = bytes(uc.mem_read(S('config'), 64))
    saved = [before]                                     # what the firmware last saved: a restart begins with it
    def save(uc):
        saved[0] = bytes(uc.mem_read(S('config'), 64))
        uc.reg_write(UC_ARM_REG_R0, 0); uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    h_save = g['hooks']['UIActions::config_save']        # emu_dt's does nothing: replaced like h_touch above
    h_save.__code__ = (lambda uc, a, s, _: save_ref[0](uc)).__code__
    h_save.__globals__['save_ref'] = [save]
    try:
        if first:                                        # a new unit is started twice
            steps = plan[:]
            if first == 'skipped': plan[:] = (marks if dead else []) + ['cancel']
            call('dt_first_start')
            if plan: return f'first start: {len(plan)} steps not taken'
            uc.mem_write(S('config'), saved[0])
            plan[:] = ['cancel']
            call('dt_first_start')
            if not plan: return 'the set-up came back at the second start'
            plan[:] = steps if first == 'skipped' else []
            if dead: return 'kept'
        if first != 'done': call('ui_touch_cal_exec')    # Settings > Touch calibration
    except SystemExit:
        return 'STUCK'
    uc.hook_del(h1); uc.hook_del(h2)
    if cancel: return 'kept' if bytes(uc.mem_read(S('config'), 64)) == before else 'CHANGED'
    flags = uc.mem_read(S('config') + g['layout'].offset('config_t', 'dt') + 1, 1)[0]
    if asks:
        if plan: return f'{len(plan)} steps not taken'
        if bool(flags & 1) != (not end.endswith('low')): return f'turned to {end!r}, stored {flags & 1}'
    if jogs:
        if bool(flags & 2) != rev: return f'up came as {jog}: stored as {"reversed" if flags & 2 else "normal"}'
        if bool(call('dt_ports_left') & 0xff) != left: return f'the picture shows the ports on the {"right" if left else "left"}'
        if uc.mem_read(w, 1) != uc.mem_read(r, 1): return 'the held jog is still in the queue'
    worst = 0
    for lx in range(10, LW, 46):
        for ly in range(10, LH, 30):
            uc.mem_write(w, bytes(uc.mem_read(r, 1)))
            uc.mem_write(S('touch_x'), struct.pack('<i', -999))
            t['pt'], t['reads'] = raw(lx, ly), 5
            push(1, 1); call('dt_host_next_op')
            x, y = struct.unpack('<i', uc.mem_read(S('touch_x'), 4))[0], struct.unpack('<i', uc.mem_read(S('touch_y'), 4))[0]
            worst = max(worst, abs(x - lx), abs(y - ly))
    return worst

cases = {
    'clean lift, normal panel':      dict(mirror=False, swap=False, garbage=False),
    'clean lift, mirrored panel':    dict(mirror=True,  swap=False, garbage=False),
    'normal panel':                  dict(mirror=False, swap=False),
    'mirrored panel':                dict(mirror=True,  swap=False),
    'X/Y swapped':                   dict(mirror=False, swap=True),
    'X/Y swapped, mirrored':         dict(mirror=True,  swap=True),
    'double press event':            dict(mirror=False, swap=False, bounce=True),
    'too-short tap first':           dict(mirror=False, swap=False, short=True),
    'missed cross, then done again':  dict(mirror=False, swap=False, miss=True),
    'only X mirrored':               dict(mirror=False, swap=False, mx=True),
    'only Y mirrored':               dict(mirror=False, swap=False, my=True),
    'X/Y swapped, only X mirrored':  dict(mirror=False, swap=True, mx=True),
    'cancelled with the jog':        dict(mirror=False, swap=False, cancel=True),
    # a unit whose display sits as in the first one tested: up comes as "right" with its ports on the right
    'unit A, ports right':           dict(mirror=False, swap=False, end='high', jog='R', left=False, rev=False),
    'unit A, ports left':            dict(mirror=False, swap=False, end='low',  jog='L', left=True,  rev=False),
    # and one whose display is mounted the other way round, touch mirrored with it
    'unit B, ports left':            dict(mirror=True,  swap=False, end='high', jog='L', left=True,  rev=True),
    'unit B, ports right':           dict(mirror=True,  swap=False, end='low',  jog='R', left=False, rev=True),
    'the middle first, then a text': dict(mirror=True,  swap=True,  end='middle, then low', jog='R', left=False, rev=True),
    'turning skipped':               dict(mirror=False, swap=False, end='skip', jog='R', left=False, rev=False),
    'jog skipped':                   dict(mirror=False, swap=False, end='high', jog='skip', left=False, rev=False),
    # the set-up comes up by itself once: done or skipped, the next start goes straight to the menu
    'first start, done':             dict(mirror=False, swap=False, first='done'),
    'first start, skipped, then from Settings': dict(mirror=True, swap=False, first='skipped', jog='L', left=True, rev=True),
    'first start, a panel with a dead axis, skipped': dict(mirror=False, swap=False, first='skipped', dead=True),
}
bad = 0
for name, kw in cases.items():
    if kw.get('first') and b'dt_first_start' not in open(elf, 'rb').read():
        print(f'skip {name}: no set-up at the first start in this firmware'); continue
    v = run(**kw)
    if v is None: print(f'skip {name}: no set-up at the first start on this panel'); continue
    ok = v == 'kept' or (isinstance(v, int) and v <= 6)
    bad += not ok
    print(f'{"ok " if ok else "BAD"} {name}: {v if isinstance(v, str) else f"worst error {v} px"}')
sys.exit(bool(bad))
