# How DipStick runs on the V2 firmware

DipStick was written for the NanoVNA-H4 on NanoVNA-D (C, ChibiOS, STM32F303).
The V2_2 runs a different firmware (C++, bare metal, GD32F303) with a
different RF chain, so DipStick's H4 binaries can't run on it. The port keeps
DipStick's code and gives it the host functions it expects, built on the V2
firmware.

## Layers

```
 DipStick (C)        dt_ui.c  dt_analyzer.c  dt_screens.c  dt_gfx.c  dt_fonts.c  dt_qr.c
                         |  calls NanoVNA-D names: measured[], cal_collect(), lcd_bulk(), btn_check() ...
 Host adapter        dt_host.h (the C view)  ->  dt_host.cpp + #ifdef DT_V2 in main2.cpp
                         |
 V2 firmware (C++)   sweep engine, SOL calibration, flash slots, ST7796 driver, jog/touch, USB protocol, bootloader
```

- `dt/dt_host.h` declares, in C, exactly the NanoVNA-D names DipStick uses
  (the same set as DipStick's PC simulator, `tools/sim/dt_sim.c` upstream).
- `dt/dt_core.c` compiles `dt_analyzer.c` and `dt_ui.c` as one C file against
  that header, as the H4 build includes them into `measure.c` and `ui.c`.
- `dt/dt_host.cpp` implements the names on the V2 side.
- `main2.cpp` (V2 main loop) has the pieces that need its private state, under
  `#ifdef DT_V2`.

## What maps to what

| DipStick expects (NanoVNA-D) | On the V2 |
|---|---|
| `measured[0][i]` (S11 per point) | the V2's `measured[0][i]`: same layout, two floats per point |
| draw after each sweep | main loop calls `dt_ui_draw(REDRAW_PLOT)` when `processDataPoint()` finishes a sweep |
| `cal_collect()` blocking | `UIActions::cal_collect()`, then the loop runs until the V2's collect callback fires |
| `cal_done()`, `caldata_save()`, `load_properties()` | `UIActions::cal_done()`, `caldata_save()`, `caldata_recall()` |
| `get_properties(slot)` header | read from the V2 slot (magic and checksum checked); the cal range is the slot's sweep range |
| error terms in `cal_data` | the V2 stores raw OPEN/SHORT/LOAD readings and interpolates them to any sweep inside the slot's range: DipStick only reads them for its wrong-part check |
| `lcd_bulk()` from `spi_buffer` (2048 px) | `ili9341_bulk()` from the V2's two 1024-pixel DMA buffers used as one, waiting for the DMA |
| `lcd_set_rotation()` | MADCTL written directly (`ili9341_set_madctl`), with the SAA-2N's 180° panel taken into account |
| jog events from `btn_check()` | the V2 button timer (20 Hz interrupt) queues lever events; each one becomes one pass of DipStick's input handler. The V2 driver repeats a held lever itself |
| touch | V2 XPT2046 reading, in landscape pixels as DipStick expects. The touch calibration is the port's own (three crosses, finds swapped X/Y), stored in the V2's format |
| `config._reserved[]` (theme, flags, band) | a small `dt_config_t` inside the V2 `config_t`, saved with it |
| saved results page | one 2 KB flash page below the config |
| DFU mode | warm reset into the V2 bootloader |

## What changed in DipStick's own files

All changes are marked `#ifdef DT_V2`; the H4 code is still there.

- `dt_ui.c`
  - Settings: no Brightness, SD backup/restore or Generator chip (the V2_2
    has none of them).
  - Calibration presets: a fourth, 1–3 GHz; "This band only" goes to the last
    slot.
  - No built-in starter calibrations: they are another H4's raw data.
  - Screen setting: the SAA-2N's upright view is DipStick's alternative
    rotation, so that's the default and it is labelled Normal.
  - About text names this port.
- `dt_analyzer.c`
  - No calibration spike repair. It fixed glitches from the H4's 300 MHz
    generator switch and works on error terms; the V2 has neither.
- `dt_screens.c`: the About text.
- On the Plus4 (`DT_PLUS4`): its own About line, and no port picture yet. See
  [PLUS4.md](PLUS4.md).
- The SWR, impedance, dip, bandwidth and cable maths is unchanged, and so is
  the V2's measurement and calibration maths.

## Flash and RAM

```
0x08000000  bootloader               16 KB  (never written)
0x08004000  firmware                176 KB
0x08030000  DipStick saved results    2 KB
0x08030800  config                    2 KB  (touch calibration, settings)
0x08031000  5 calibration slots   5 x 12 KB
0x08040000  end
```

The stock V2 build has 7 slots of 18 KB and a 112 KB firmware area. DipStick
needs about 60 KB more, so slots are sized for 201 points (12 KB each) and
there are five of them. `./build-saa2n.sh` checks the layout at compile time.

RAM is 48 KB. To fit DipStick's screen renderer (8 KB display list):

- the stock V2 graph and menus (`plot.cpp`, `ui.cpp`) are left out of the
  build (`dt_v2stubs.cpp` stands in for the few hooks still called);
- the time-domain buffer is the same memory as the sweep (DipStick never uses
  time domain);
- PC sweeps over USB are limited to 512 points (the per-point ecal table).

That leaves about 4.5 KB for the stack.

## Rescue paths

The SAA-2N's bootloader fails USB enumeration when started from power-on
(jog left), but works when started by a warm reset. So every image keeps two
warm-reset paths that don't depend on DipStick: jog in or right held at
power-on (checked in the first instructions of `main()`, before any hardware
setup), and USB register 0xEF = 0x5E. `tools/emu/emu_boot.py` checks both in
the emulator before a release.

## The port picture in the calibration wizard

DipStick's wizard draws the H4's ports on the short top edge. The SAA-2N has
both SMA ports on a long side: on the right with PORT 1 below, or on the left
with PORT 1 on top, depending on how the unit is held. Displays are mounted
either way round in the case, so Settings > Screen doesn't tell which. The jog
and the ports are both fixed to the case, so the set-up at the first start
(`turn_ask()` and `jog_ask()` in `dt/dt_host.cpp`) finds it from the jog: up
comes as "right" with the ports on the right, and as "left" with the ports on
the left. It is kept in `UI_OPTIONS_PORTS_TOP`, and `dt_ports_left()` turns the
picture in `dt/dt_port_arrow.h` with it and with Settings > Screen. DipStick's
`dt_screens.c` includes it in place of its own `port_arrow()` when the build
defines `DT_HOST_PORT_ARROW` (set in the Makefile). The hook is in
DipStick itself (PR #21, since DT-1.13), so every file in `dt/` that comes from
DipStick is an exact copy: a sync is a plain copy.
