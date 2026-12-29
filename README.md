# DipStick for the NanoVNA V2_2 (Zeenko SAA-2N)

Turn a 4" NanoVNA V2_2, such as the Zeenko **SAA-2N**, into an easy handheld
antenna analyzer: pick a band, read the SWR. Calibration walks you through it,
one part at a time.

This is a port of **[DipStick](https://github.com/HamRadioDude/NanoVNA-DipStick)**
by HamRadioDude ("Dude Tested"), which was written for the NanoVNA-H4. DipStick's
screens and antenna tools are unchanged. Underneath, they now run on the open
**[NanoVNA V2 firmware](https://github.com/nanovna-v2/NanoVNA2-firmware)**
instead of NanoVNA-D, so they work on V2 hardware, which the original doesn't
support. Everything this port builds on is listed under [Credits](#credits).

> **SAA-2N owners: this unit's DipStick now lives in DipStick itself.**
> - **Download:** [DipStick 2.0 for the SAA-2N](https://github.com/HamRadioDude/NanoVNA-DipStick/releases/tag/saa2n-2.0),
>   on HamRadioDude's page. It is this port, with the same screens and features
>   as V2-1.0, and it keeps your V2-1.0 calibrations. We ran that exact file on
>   our SAA-2N before it was released. The [install guide](doc/INSTALL.md) here
>   works for it.
> - **Problems and ideas:** [his issues page](https://github.com/HamRadioDude/NanoVNA-DipStick/issues).
> - **The SAA-2N build here is frozen at V2-1.0.** It stays up as a fallback,
>   and new versions come from his page.
>
> **Plus4 owners: you're in the right place.** The
> [Plus4 build](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/releases/tag/V2-1.2-plus4)
> still comes from this repository. It is unofficial, so please report problems
> with it [here](../../issues), not to HamRadioDude or the NanoVNA V2 developers.
>
> If DipStick is useful to you, thank its author through the links on its About
> screen.

**Last SAA-2N version here: V2-1.0** (frozen), based on DipStick **DT-2.01**.
What changed in each version is in [CHANGELOG.md](CHANGELOG.md).

| Main menu | Bands | Calibrate | Calibration wizard |
|---|---|---|---|
| ![Main menu](doc/img/main-menu.png) | ![Bands](doc/img/bands.png) | ![Calibrate](doc/img/calibrate.png) | ![Calibration wizard](doc/img/calibrate-open.png) |

| Cable Check | Coax Test | Settings | About |
|---|---|---|---|
| ![Cable Check](doc/img/cable-check.png) | ![Coax Test](doc/img/coax-test.png) | ![Settings](doc/img/settings.png) | ![About](doc/img/about.png) |

The screenshots above come from this firmware running in the emulator
(`tools/emu/emu_dt.py`). A main menu captured from a real SAA-2N over USB
is [here](doc/img/real-unit-main-menu.png) (V2-0.8), and so is
[Cable Check on a 10 ft RG-58 cable](doc/img/real-unit-cable-check.png), far end
open: it reads 9.97 ft. The measurement screens
(Antenna Check, charts, Tune Mode) look exactly as they do in
[DipStick's own screenshots](https://github.com/HamRadioDude/NanoVNA-DipStick#readme).

## Hardware

| | |
|---|---|
| **Built for** | The GigaDevice GD32F303 processor of the NanoVNA V2_2 design. Some units are reported to have an Artery AT32F403A instead: see [GD32 or AT32?](#gd32-or-at32) |
| **Tested on** | Zeenko SAA-2N (shows HW 2_2): GD32F303CCT6 (read off the chip), 4" 480 x 320 ST7796 screen, resistive touch, 3-way jog lever |
| **Should work on** | Other 4" NanoVNA V2_2 boards with the ST7796 screen (if the picture is upside down, change Settings > Screen) |
| **Plus4** | NanoVNA V2 Plus4 / Plus4 Pro: a separate file, [V2-1.2-plus4](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/releases/tag/V2-1.2-plus4), tested on three units ([doc/PLUS4.md](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/blob/plus4/doc/PLUS4.md)). Don't flash the normal file to a Plus4 |
| **Not for** | 2.8" V2 units (this build is laid out for a 320 x 480 screen, so theirs turns white with lines; miertink has a [separate 2.8" V2_2 build](https://github.com/miertink/NanoVNA-V2-DipStick) with a [browser flasher](https://miertink.github.io/NanoVNA-V2-DipStick/), an experimental test version, not tested here), the 3" SAA-2 with SMA connectors (different screen: it stays white; flash its own firmware to go back. AllanRichardson has an [experimental version for it](https://github.com/AllanRichardson/NanoVNA-V2-DipStick/releases), not tested here), V2_2 units with a 3.4" screen (3.2" in the screen's documentation; also white with this build; [one owner reports](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/9) that AllanRichardson's version works, with few features and a few bugs, and went back to the original firmware), NanoVNA-F V2 (DipStick has [its own builds](https://github.com/HamRadioDude/NanoVNA-DipStick/releases) for it), NanoVNA-H / H4 (use [DipStick](https://github.com/HamRadioDude/NanoVNA-DipStick) itself) |

### GD32 or AT32?

This firmware is built for the GigaDevice **GD32F303**, the processor in the
NanoVNA V2_2 design and in Zeenko's own schematic for it. Some SAA-2 and
SAA-2N units are reported to have an Artery **AT32F403A** instead: Zeenko's current factory
firmware is built with Artery's libraries, and
[juanvelo's SAA2-DipStick](https://github.com/juanvelo/SAA2-DipStick), a
separate DipStick-style firmware written from scratch (not this port), is
made for that chip. **This firmware has not been tried on an AT32 unit.**

Both kinds use the same bootloader and the same flashing tools, so the tools
can't tell you which one you have, and they load either file without
complaint. The only sure way is to look at the chip:

1. Switch the unit off, unplug it, and open the case.
2. Find the main processor: the largest square chip, with contacts on all four sides. The
   first line printed on it starts with **GD32** or **AT32**. On our SAA-2N it is marked U303
   on the board, next to the USB socket, and looks like this:

   <img src="doc/img/gd32-chip.jpg" alt="The GD32F303CCT6 processor on our SAA-2N, marked U303" width="240">

3. **GD32F303** (for example GD32F303CCT6): this firmware is for you.
   **AT32F403A**: it hasn't been tried here. If you try it anyway, please
   [open an issue](../../issues) with what happened, or use juanvelo's
   firmware, which is made for that chip.

Either way, flashing never overwrites the bootloader, so you can always go
back: hold the jog right while you switch on, and flash your factory firmware
from [zeenko.tech](https://zeenko.tech/).

## What you get

Everything in DipStick DT-2.01 that the V2_2's hardware can do:

- **Calibration wizard**: OPEN, SHORT, LOAD on PORT 1, with a check that
  catches the wrong part. Saved by range: **HF all bands** (1.5–31 MHz),
  **VHF/UHF** (45–475 MHz), **LoRa/33cm** (800–1000 MHz), the new
  **1 to 3 GHz** (23 cm, 2.4 GHz), or one band. An optional **THRU** step
  (a cable from PORT 1 to PORT 2) adds what the PORT 2 screens need.
- **Antenna Check**: big SWR at your target frequency, best SWR and where it
  is, impedance, 2:1 bandwidth, a lengthen / shorten hint. MODE (CW, digital,
  SSB, AM, FM) puts the target in the middle of that part of the band plan, or
  tap TARGET to type an exact frequency.
- **Band presets** from 160 m to 23 cm, LoRa 433/868/915, Airband, MURS,
  Marine, GMRS/FRS, CB and ADS-B (978 and 1090 MHz), with band edges and MODE targets for your ITU
  region (Settings > ITU region; Region 2, the Americas, by default).
- **Custom range**: type a start and an end, and it works like a band of your
  own in Antenna Check, the charts and Tune Mode. A TARGET typed outside the
  sweep goes to the band that has it, or to a custom range around it.
- **Multi-band scan, Tune Mode, SWR Chart, Cable Check, Saved Results**, help
  pages, themes, 75 Ω reference.
- **Advanced** (on the main menu): the Smith and R + jX charts (they mark
  where the antenna is resonant) and Coax Test, and the **PORT 2 screens**:
  **Loss / Gain** through a cable, attenuator or amplifier, **Filter Check**
  (band-pass, low-pass, high-pass or notch, with its 3 dB edges) and
  **Choke Check** (common-mode rejection, 160 m to 2 m). Hold the push in one
  of them to go back to Advanced, and again for the main menu.

How it differs from DipStick on the H4:

| | H4 (DipStick) | V2_2 (this port) |
|---|---|---|
| Frequency range | up to 1.5 GHz (harmonics above 300 MHz) | 50 kHz to 3 GHz (the V2_2 rating), hence the 1–3 GHz preset |
| Calibration slots | 7 | 5 (four ranges and one band) |
| Starter calibrations | built in | none: calibrate once with your kit (about a minute) |
| "Everything" calibration (1.5–1000 MHz in one go) | yes | not yet: on the V2 that slot holds 1–3 GHz |
| SD card backup | yes (hardware 4.3+) | no (the V2_2 has no card slot) |
| Brightness setting | yes | no (the V2_2 backlight isn't dimmable) |
| Generator chip setting | yes | not needed |
| Firmware update | DFU mode | V2 USB bootloader: Settings > Firmware update, or hold the jog in or right at power-on |
| PC software over USB | NanoVNA-D | V2 protocol (NanoVNA-QT, NanoVNA-Saver); sweeps up to 512 points from the PC |

The measurement itself (sweep, calibration maths) is the V2 firmware's own,
unchanged. DipStick's analysis (SWR, impedance, dip finding, cable maths) is
unchanged too. See [doc/PORTING.md](doc/PORTING.md) for exactly what changed.

## Install

Full steps, including how to get back to the factory firmware:
**[doc/INSTALL.md](doc/INSTALL.md)**. In short:

1. Download the `.bin` file from
   [DipStick 2.0 for the SAA-2N](https://github.com/HamRadioDude/NanoVNA-DipStick/releases/tag/saa2n-2.0)
   (this port's own builds are still on the [Releases](../../releases) page).
2. Put the unit in its bootloader. From Zeenko's firmware: CONFIG > SETTINGS >
   BOOTLOAD > RESET AND ENTER BOOT. From this firmware: Settings > Firmware
   update, pressed twice.
3. `python3 bootload_firmware.py -s /dev/ttyACM0 -f <the file you downloaded>`
4. On first start: follow the short set-up (three crosses, which end is up, push
   the jog up), then Calibrate.

Flashing replaces the factory firmware and erases your saved calibrations and
touch calibration (nothing else is stored on the unit). Like any third-party
firmware, you install it **at your own risk**.

## Quick start

1. **Main menu > Calibrate > HF all bands.** Attach OPEN, SHORT, LOAD to PORT 1
   as the screen asks. About a minute, once per range.
2. **Antenna Check > BAND > HF > 20m.** Read the big number.
3. Move the target frequency with the jog, follow the SHORTEN / LENGTHEN hint,
   sweep again.

Calibrate where your antenna connects (the end of your cable or adapter), and
again when you change cables or adapters. A quick check: with the LOAD on
PORT 1, Antenna Check should read SWR 1.0.

## Controls

The V2_2's jog is a 3-way lever.

| | Push either way | Press in | Hold in |
|---|---|---|---|
| Lists | move selection | open | back |
| Antenna Check | move target frequency | next MODE | main menu |
| Tune Mode | move frequency | next step size | main menu |
| Charts | move marker | next chart | the menu you opened it from |

Hold the lever over to keep moving. Everything also works by touch: the soft
keys along the bottom (MENU or BACK is always the one on the right), list rows,
and a tap on a title with a **?** for help.
If the lever moves the selection the wrong way, change Settings > Jog
direction.

## Building

```
git clone --recurse-submodules https://github.com/ukbodypilot/NanoVNA-V2-DipStick.git
cd NanoVNA-V2-DipStick
./build-saa2n.sh          # binary.bin: DipStick for the SAA-2N
./build-saa2n.sh stock    # the stock V2 interface, same board settings
```

Needs `arm-none-eabi-gcc` (tested with 16.2) and Python 3. More, including
the PC emulator that renders every screen from the real firmware image:
**[doc/BUILDING.md](doc/BUILDING.md)**.

### Source map

| File | What it does |
|---|---|
| `dt/dt_ui.c`, `dt/dt_analyzer.c` | DipStick's interface and analysis, from DT-2.01; V2 changes marked `DT_V2`, and two lines marked `PORT CHANGE` |
| `dt/dt_screens.c`, `dt/dt_gfx.c`, `dt/dt_fonts.c`, `dt/dt_qr.c` | DipStick's screen drawing, renderer, fonts and QR codes; one line marked `PORT CHANGE` (the THRU picture) |
| `dt/dt_port_arrow.h` | This port's pictures of its connectors, for the calibration and THRU steps |
| `dt/dt_host.h` | What DipStick's C code sees of the V2 firmware |
| `dt/dt_core.c` | Builds `dt_ui.c` and `dt_analyzer.c` as one unit, plus the input bridge |
| `dt/dt_host.cpp` | The V2 side: sweeps, calibration slots, screen, jog and touch, flash |
| `dt/dt_v2stubs.cpp` | Stands in for the stock V2 graph and menus, which this build leaves out |
| `main2.cpp` | V2 main loop; DipStick hooks under `#ifdef DT_V2`, plus the rescue paths |
| `gd32f303cc_with_bootloader_saa2n.ld` | Flash layout for this build |
| `tools/` | Screenshot, bootloader and probe tools, and the emulators |

## Credits

This port only exists because of the people below. Thank you.

- **[DipStick](https://github.com/HamRadioDude/NanoVNA-DipStick)** by
  **HamRadioDude** (Dude Tested): every screen, the calibration wizard, the
  antenna and cable analysis, the band presets, the renderer and fonts. If
  you enjoy it, support the author:
  [Buy Me a Coffee](https://buymeacoffee.com/hamradiodude), or the
  Dude Tested YouTube channel (QR codes on the About screen). DipStick's own
  contributors are credited in
  [its README](https://github.com/HamRadioDude/NanoVNA-DipStick#contributors).
- **[NanoVNA V2 firmware](https://github.com/nanovna-v2/NanoVNA2-firmware)**:
  **Gabriel Tenma White** (gabu-chan, also [mculib](https://github.com/gabriel-tenma-white/mculib)),
  **DiSlord**, and the other contributors in this repository's history: the
  sweep engine, calibration, USB protocol, bootloader and drivers this port
  runs on. Project site: [nanorfe.com](https://nanorfe.com/nanovna-v2.html).
- **[NanoVNA-D](https://github.com/DiSlord/NanoVNA-D)** by **DiSlord**, which
  DipStick was built on.
- **[NanoVNA](https://github.com/ttrftech/NanoVNA)** by **edy555**
  (TAKAHASHI Tomohiro, ttrftech), where it all started.
- **[libopencm3](https://github.com/libopencm3/libopencm3)** (GD32F3 port by
  the NanoVNA V2 project).
- DipStick's ideas from **[NanoAnalyzer](https://github.com/pcpackrat/NanoAnalyzer)**
  by pcpackrat (power-on band, CB and 23 cm presets).
- Text: **Atkinson Hyperlegible** by the Braille Institute (SIL Open Font
  License 1.1); Ohm sign from DejaVu Sans. See `dt/FONTS-LICENSE.md`.

### Licenses

GPL v3 or later (see [LICENSE](LICENSE)), the same as DipStick, NanoVNA-D and
NanoVNA. Each source file keeps its original notice: some parts are LGPL v3
(libopencm3-derived USB code) or MIT (touch driver, FFT), both compatible.
The original V2 firmware README is in
[doc/README-NanoVNA-V2.md](doc/README-NanoVNA-V2.md).

Not affiliated with HamRadioDude, the NanoVNA V2 project, Zeenko or any
analyzer maker. "SAA-2N" is Zeenko's product name, used only to say which
hardware this runs on. The NanoVNA puts out a very low-power signal and is not
for measuring transmitter power: never connect it to a transmitter.
