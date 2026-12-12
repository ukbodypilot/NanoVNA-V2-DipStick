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
make BOARDNAME=board_v2_2 DT=1 LDSCRIPT=./gd32f303cc_with_bootloader_saa2n.ld \
  EXTRA_CFLAGS="-DSWEEP_POINTS_MAX=201 -DDISPLAY_ST7796 -DDEFAULT_UI_OPTIONS=1 \
                -DSAVEAREA_MAX=5 -DSAVEAREA_BYTES_CFG=12288 -DAPP_FLASH_END=0x08030000"
```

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
python3 -m venv emu && emu/bin/pip install unicorn pillow
```

**`emu_dt.py`** runs DipStick's interface from `binary.bin`: the startup
code, the C++ constructors, then `dt_ui_start()` and the input path, with
scripted jog presses and taps. Only hardware-facing functions are replaced
(the LCD strip writes are captured into a framebuffer). It saves PNGs:

```
emu/bin/python tools/emu/emu_dt.py binary.bin binary.elf out "SHOT:menu,C,SHOT:bands,P:150:463,SHOT:back"
```

Steps: `R` / `L` jog, `C` press, `LONG` hold in, `P:x:y` tap at portrait
pixel x,y, `T:x:y` tap at landscape x,y, `SWEEP` a sweep finished,
`SHOT:name` save `out/name.png`. It stops with an error if the code faults or
never returns. The screenshots in the README come from it.

**`emu_boot.py`** runs the image from reset with a simulated jog, and checks
the rescue path: `none` must reach `board::boardInit()`, `center` and `right`
must write the bootloader magic and request a reset.

```
emu/bin/python tools/emu/emu_boot.py binary.bin binary.elf center
```

**`emu_touchcal.py`** runs the touch calibration against simulated panels
(normal, mirrored, X/Y swapped, garbage while the finger lifts), then checks
touches all over the screen:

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

Run all four before flashing a new build.
