# Building and testing

## Toolchain

- `arm-none-eabi-gcc` and newlib (tested with 16.2; Debian/Ubuntu:
  `sudo apt install gcc-arm-none-eabi`)
- GNU make, Python 3
- The submodules: clone with `--recurse-submodules`, or run
  `git submodule update --init`

## Build

```
./build-saa2n.sh          # DipStick (DT=1), the SAA-2N flash layout
./build-saa2n.sh stock    # the stock V2 interface, original layout
./build-plus4.sh          # DipStick test build for the V2 Plus4 (see PLUS4.md)
```

The output is `binary.bin`, linked for the bootloader at 0x08004000; the
script checks that, and logs the full build to `build.log`. It also builds
libopencm3 the first time.

What the script passes, if you'd rather call make yourself:

```
make BOARDNAME=board_v2_2 DT=1 OPT=-Os LDSCRIPT=./gd32f303cc_with_bootloader_saa2n.ld \
  EXTRA_CFLAGS="-DSWEEP_POINTS_MAX=201 -DDISPLAY_ST7796 -DDEFAULT_UI_OPTIONS=1 \
                -DSAVEAREA_MAX=5 -DSAVEAREA_BYTES_CFG=12288 -DAPP_FLASH_END=0x08030000 \
                -DMESSAGELOG_SIZE=256"
```

- `OPT=-Os` builds the whole firmware for size (the Makefile's default is
  `-O2`). It frees about 19 KB, which DipStick 2.0 needs; sweeps take the
  same time on a real SAA-2N, since the hardware sets their speed.
- `DT_FEATURES` in the Makefile switches on DipStick 2.0's features (Custom
  range, the PORT 2 screens, the resonance marks and the rest). They are set
  there, not in a header, because `dt/dt_screens.c` sees only
  `dt/dt_screens.h` and the switches change the screens' shared structures:
  every file must be built with the same set.

Gotchas found on the way:

- libopencm3's top-level Makefile mis-quotes `SRCLIBDIR` under make 4.4;
  `build-saa2n.sh` builds the library directly.
- libopencm3's `genlink` can regenerate the linker script; pass `-o <ldscript>`
  to make (the script does) and check the vector table address.
- `DEFAULT_UI_OPTIONS=1` is the SAA-2N's 180° panel (UI_OPTIONS_FLIP).

## The emulator

`tools/emu/` runs the real firmware image in [Unicorn](https://www.unicorn-engine.org/)
on a PC. Set it up once:

```
python3 -m venv emu && emu/bin/pip install -r tools/emu/requirements.txt
```

It also needs `arm-none-eabi-nm` (from the ARM toolchain) on the PATH. The
scripts read the firmware's symbols and, from the debug info the build writes,
its structure layouts (`elfinfo.py`), so they follow the code when it changes:
a renamed function or field stops a script with an error naming it, instead of
a wrong result.

**`check.py`** runs everything below on one image and prints `ALL PASSED`
or what failed (exit status 1). Run it before flashing a new build:

```
emu/bin/python tools/emu/check.py binary.bin binary.elf
```

It takes under a minute. For the SAA-2N it walks a fixed tour of the screens,
checking at every step that it reached the screen it meant to, and compares each, pixel for pixel, with the fingerprints in
`tools/emu/golden-saa2n.txt`; it also checks start-up keys, the bootloader,
touch calibration and, from DT-1.17, that a band change never shows the old
band's sweep. For a Plus4 image it runs `emu_plus4.py` and compares with
`golden-plus4.txt`. The pictures it took are kept in a temporary folder
named in its first line.

When a change is meant to change what is drawn (a DipStick update, say),
look at those pictures, then record them as the new reference with
`check.py binary.bin binary.elf --update` and commit the golden file with
the change. A change that should not touch the screens, such as building for
size, must pass without `--update`.
`--no-screens` runs everything except the pixel comparison, for automatic
builds where screen changes are expected.

**`emu_dt.py`** runs DipStick's interface from `binary.bin`: the startup
code, the C++ constructors, then `dt_ui_start()` and the input path, with
scripted jog presses and taps. Only hardware-facing functions are replaced
(the LCD strip writes are captured into a framebuffer). It saves PNGs:

```
emu/bin/python tools/emu/emu_dt.py binary.bin binary.elf out "SHOT:menu,TAP:Settings,EXPECT:SETTINGS,SHOT:settings"
```

Steps: `R` / `L` jog, `C` press, `LONG` hold in, `SHOT:name` save
`out/name.png`. `TAP:label` taps the middle of a text where the firmware drew
it (read from DipStick's display list), so it works whatever the panel size.
`EXPECT:title` stops with an error unless the screen's title is `title`, and
`EXPECT:#n` does the same for the screen number (`DT_SCR_*` in
`dt_screens.h`); `TITLE` prints the title. `P:x:y` and `T:x:y` tap at a
portrait or landscape pixel.
For measurements: `CAL` puts a saved HF ALL calibration (1.5 to 31 MHz) in
place, checked by the firmware's own `get_properties()`; `SWEEP` fills in a
sweep of an antenna dipping at 14.2 MHz over whatever range DipStick last set,
and marks it as a completed sweep of that range; `STALE` redraws without
marking it, as a sweep left over from the previous range would; `FLAG`
prints `dt_sweep_fresh`. For example, Antenna Check on 20 m:

```
emu/bin/python tools/emu/emu_dt.py binary.bin binary.elf out "CAL,TAP:Antenna Check,C,R,R,R,R,R,C,SWEEP,SHOT:20m"
```

 It stops with an error if the code faults or
never returns. The screenshots in the README come from it.

**`emu_boot.py`** runs the image from reset with a simulated jog, and checks
the rescue path: `none` must reach `board::boardInit()`, `center` and `right`
must write the bootloader magic and request a reset.

```
emu/bin/python tools/emu/emu_boot.py binary.bin binary.elf center
```

**`emu_touchcal.py`** runs the touch calibration against simulated panels
(normal, mirrored, X/Y swapped, garbage while the finger lifts), then checks
touches all over the screen. It also starts a new unit twice, to check that the
first start's set-up doesn't come back once it was done or skipped:

```
emu/bin/python tools/emu/emu_touchcal.py binary.bin binary.elf
```

**`emu_plus4.py`** runs the whole Plus4 image from reset, with a stand-in for
NanoRFE's measurement code that sends sweeps of a simulated antenna through an
imperfect port. It goes through the real main loop, calibration and flash
saving, and checks that every sweep is waited for in full and that nothing is
written to NanoRFE's flash or the app:

```
emu/bin/python tools/emu/emu_plus4.py binary.bin binary.elf out "WAIT:200,C,C,WAIT:600,C,WAIT:800,C,WAIT:800,C,WAIT:1200,SHOT:cal,REBOOT,WAIT:500,L,C,WAIT:4000,SHOT:scan"
```

**`emu_bootloader.py`** runs the V2 bootloader (`bootloader/binary.bin`) with
the image in flash and checks that it starts the image, or stays in the
bootloader when the magic is set.

**`emu_plus4.py`** (Plus4 builds, from the `plus4` branch) runs the whole
image from reset, through the real main loop, with a stand-in for NanoRFE's
closed measurement code that sends sweeps of a simulated antenna through a
simulated, imperfect test port. Scripted jog presses go through the real
calibration wizard and analysis, and every wait for a full sweep is checked.
It says nothing about the real hardware or NanoRFE's real code:

```
emu/bin/python tools/emu/emu_plus4.py binary.bin binary.elf out "WAIT:300,C,WAIT:200,SHOT:menu"
```

Steps: `R` `L` `C` `LONG` jog, `WAIT:ms` let simulated time pass,
`DUT:ant|open` what is on PORT 1, `REBOOT`, `SHOT:name`.

**Porting to another screen or board?** These scripts are a quick way to see
your screens without hardware. Nothing in them assumes the 4" panel: the
panel size is what the firmware draws first, the touch calibration's crosses
and simulated panel follow it, and the walk in `check.py` taps texts by name.
On another panel size, run `check.py binary.bin binary.elf --no-screens` (the
reference pictures are the 4" ones) and look at the pictures it names: a
layout that clips or overlaps shows straight away. It has been run on a
240 x 320 build of the 3" SAA-2.
