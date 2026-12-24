# DipStick on the NanoVNA V2 Plus4

> **Release: [V2-1.1-plus4](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/releases/tag/V2-1.1-plus4)**
> (DipStick DT-2.01). Run on three real Plus4s, covering the two screens they
> come with ([#4](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/4)):
> bumbblebee's usual screen, KaJa0304's ILI9488, and Highspeedy's, whose false
> calibration warning 1.1 fixes. Flashing, calibration with
> the THRU step, an antenna, a cable, Loss / Gain through a cable (0 dB) and
> Filter Check all worked. It is for a genuine NanoRFE V2 Plus4 / Plus4 Pro
> only. It is not for the SAA-2N or other V2 boards: use the
> [normal release](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/releases/tag/V2-1.0).

**The small print:** we still don't have the hardware ourselves. Earlier versions of this notice warned that flashing could make the device detonate, melt your face off, or open a wormhole for an invading alien armada. After several test builds on two units with no detonations, all faces intact and no aliens, the wormhole is now "very unlikely". If you do see one, please include the firmware version and a photo in your report. 👽

*(The small print is a joke. The part about not having the hardware ourselves is not.)*

## Before you flash

- Download NanoRFE's own firmware for your unit from
  [nanorfe.com](https://nanorfe.com/nanovna-firmware.html) ("V2 Plus4 / Plus4
  Pro"). That is your way back.
- You lose your saved calibrations and the touch calibration. You will need to
  calibrate again after going back.

## Flash it

The same way as NanoRFE's own files, from
[their instructions](https://nanorfe.com/nanovna-firmware.html):

1. Switch the unit off.
2. Hold the jog **left** and switch it on. The screen turns white: let go.
3. Connect USB, open NanoVNA-QT, pick the unit in the Device menu, and choose
   the `plus4-dipstick-….bin` file.

The unit restarts by itself. The Plus4 file is linked at 0x08008000, like
NanoRFE's. NanoVNA-QT and `bootload_firmware.py` both ask for 0x08004000 on
every board, for NanoRFE's Plus4 files too, so their bootloader must put it in
the right place. Please use NanoVNA-QT, as that is what NanoRFE documents.

**To go back**, do the same with NanoRFE's file. Nothing in DipStick writes to
NanoRFE's bootloader or measurement code (the first 32 KB of flash).

## What to look at

1. Does it start, and is the picture the right way up? It was on both units. Settings > Screen turns the ILI9488 screen; on the usual Plus4 screen it stays at Normal, as that screen can't be turned.
2. Does the jog move the selection the right way? (Settings > Jog direction.)
3. Settings > Touch calibration, then does touch land where you tap?
4. With the screen upright, PORT 1 is at the lower right and PORT 2 above it.
   The calibration wizard has no picture of them yet. Is yours the same?
5. Calibrate > HF all bands. Then Antenna Check with the LOAD on PORT 1 should
   read SWR 1.0.
6. An antenna you know: does it agree with the factory firmware?
7. After switching off and on, is the calibration still there?

New with DipStick 2.0:

8. After the LOAD, Calibrate offers a **THRU** step: join PORT 1 to PORT 2
   with a short cable and press MEASURE. Then Advanced > **Loss / Gain**
   through that cable should read close to 0 dB. Filter Check and Choke Check
   are there too, if you have a filter or choke to try.
9. Bands > **Custom range**: type a start and an end inside a calibrated range.
10. On a unit whose touch was never calibrated, the three crosses now come up
    by themselves at the first start (press the jog in to skip).

Settings > About shows the screen's ID bytes after the version (`5400 8000 6600 18` on the ILI9488, `FFFF FFFF FFFF 16` on the usual screen). If yours shows something else, please post it.

Photos help. Please report in
[issue #4](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/4), good or bad.

## Known limits

- DipStick's screens stop at 3 GHz, as on the SAA-2N. PC software over USB can
  still ask for the Plus4's full range.
- Newer Plus4 bootloaders may differ from the 2022 source this is built on. We
  compared how NanoRFE's 2022 and December 2025 firmware call the measurement
  code and the calls we use are the same.

## How it works

NanoRFE published the Plus4's application source in
[NanoVNA2-firmware](https://github.com/nanovna-v2/NanoVNA2-firmware) (GPL).
The measurement itself is closed: it lives with the bootloader in the first
32 KB of flash and is called through one entry point. This port only uses the
published interface.

| | SAA-2N (V2_2) | Plus4 |
|---|---|---|
| Firmware starts at | 0x08004000 | 0x08008000 |
| Room for the firmware | 176 KB | 160 KB |
| RAM | 48 KB | 47 KB (the last 1 KB is NanoRFE's) |
| Measurement | our code, on TIM1 | NanoRFE's code |
| DipStick's clock | TIM1 | TIM2 (`dt_time_us()`) |
| Points in a sweep | `vnaMeasurement.sweepPoints` | `currSweepArgs.nPoints` |

Two more differences in `main2.cpp`: the Plus4 sweeps faster, so a sweep is
only shown when all its points arrived; and the boot rescue (jog in or right at
power-on) is kept, though a genuine Plus4 should also have the usual jog left.

Build with `./build-plus4.sh`. `tools/emu/emu_plus4.py` runs the whole image;
see [BUILDING.md](BUILDING.md).
