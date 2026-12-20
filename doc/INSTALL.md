# Installing DipStick on a NanoVNA V2_2 / SAA-2N

## Before you start

- **What you lose:** your saved calibrations and the touch calibration. We
  found no separate factory calibration in Zeenko's firmware. If your unit came
  with one already saved in a slot, flashing erases it too. Either way, you
  recalibrate with the kit that came with the unit (about a minute per range).
- **Your way back:** keep a copy of your unit's factory firmware. For the
  SAA-2N, Zeenko publishes it on [zeenko.tech](https://zeenko.tech/); flash it
  the same way as below to go back.
- **You need:** a USB cable, Python 3 with `pyserial` (`pip install pyserial`),
  and `bootload_firmware.py` from this repository. Tested from Linux; macOS
  should work the same. On Windows NanoVNA-QT is the easier way, with no Python
  needed: see [On Windows](#on-windows) below.

## 1. Put the unit in its bootloader

The bootloader is a small program at the start of the flash. Flashing never
overwrites it.

| Running | How |
|---|---|
| Zeenko's firmware | CONFIG > SETTINGS > BOOTLOAD > RESET AND ENTER BOOT |
| Stock V2 firmware | CONFIG > BOOTLOAD |
| This firmware | Settings > Firmware update, press twice (a FIRMWARE UPDATE screen stays up) |
| This firmware, over USB | `python3 tools/enter_bootloader.py /dev/ttyACM0` |
| This firmware, won't start | hold the jog **in** or **right** while switching on |

**SAA-2N note:** the usual V2 trick, holding the jog **left** while switching
on, does start the bootloader, but on the SAA-2N we tested the bootloader then
fails to connect over USB (Linux: `device descriptor read/64, error -32`;
Windows: "Device Descriptor Request Failed"). It depends on the unit: on
another SAA-2N, bought in 2020, it connects every time
([issue #9](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/9)), so it is worth a try. Starting it from a running
firmware works every time, which is why this firmware adds the jog in/right
power-on path and the USB command above.

The bootloader itself never draws on the screen, and the screen keeps whatever
was on it, so what you see depends on how you got there:

| Way in | Screen in the bootloader |
|---|---|
| Settings > Firmware update (V2-0.3 on) | FIRMWARE UPDATE, Bootloader ready |
| Settings > Firmware update (V2-0.1, V2-0.2) | stays on the Settings screen ("press again") |
| `tools/enter_bootloader.py` over USB | stays on whatever was showing |
| Jog in or right held at power-on | **white** (the screen is never set up) |

None of these is a failure. To check, `python3 tools/probe.py /dev/ttyACM0`
reports `fw_major = 255` in the bootloader (1 in DipStick).

## 2. Flash

```
python3 bootload_firmware.py -s /dev/ttyACM0 -f saa2n-dipstick-V2-x.y.bin      # the file you downloaded
```

(`/dev/ttyACM0` on Linux, `/dev/cu.usbmodem…` on macOS.) It prints a row of
dots, then `Resetting`, and the unit starts DipStick.

### On Windows

The easiest way is NanoVNA-QT. These steps are from Gozdila (YO9YUL),
who flashed V2-0.7 with NanoVNA-QT v1.2 on Windows 11
([issue #9](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/9)); we have not tried them ourselves.

1. Put the unit in its bootloader, as in step 1 above.
2. Open Device Manager > Ports (COM & LPT) and note which COM port the unit is
   on. Windows' built-in driver is enough.
3. In NanoVNA-QT pick exactly that port, then Device > Update firmware, and
   choose the `.bin` file you downloaded.

Another program that works is
[NanoVNA-App](https://nanovna.com/?page_id=141) by OneOfEleven: martinrath77
flashed an SAA-2N with it in about two minutes
([issue #9](https://github.com/ukbodypilot/NanoVNA-V2-DipStick/issues/9)). We
haven't tried it ourselves, so we have no steps for it here.

`bootload_firmware.py` should run on Windows too, with a fix from miertink. Get
the current copy from this repository (older ones stop with an error about
`termios` or `tty`), and give it your COM port: `-s COM5`, for example. We have
no Windows test of our own yet.

### While it flashes

**Don't switch the unit off while it flashes.** If only the USB connection
drops, the unit should still be in the bootloader: plug back in and run the
same command again. If the power goes off partway, the half-written image may not
start. Then try the jog-left power-on bootloader: it connects over USB on some
SAA-2N units but not on others (see above). Where it doesn't, recovery needs an
SWD programmer. The jog
in/right rescue lives inside the firmware image, so it only helps once a
complete image is on the unit.

## 3. First start

A new unit starts with a short set-up, because displays and touch panels are
mounted differently from one SAA-2N to the next. Until it is done, touch can be
mirrored, so use a stylus or fingernail for the set-up and nothing else.

1. **Three crosses.** Drawn in landscape: turn the unit so the text reads the
   right way up and touch each cross on its centre.
2. **Which end is up.** The same text shows at both ends of the screen. Hold the
   unit the way you like, with the ports on the left or on the right, and touch
   the text that is the right way up.
3. **Push the jog, or the up button, up,** the way the arrow points. That sets the
   jog's direction, and the side where Calibrate shows the ports.

Pressing the jog in skips a step. The set-up comes up by itself only once: if you
skip the crosses, it stays away until you start it yourself. To do it later, or
again: Settings > Touch calibration, opened with the jog if touch is off.
Settings > Screen and Settings > Jog direction still change each one by itself.

If the crosses are refused ("Not clear, again") however carefully you touch
them, the screen lists what the panel read at each one. Post a photo of it in
an issue: it shows whether the panel reads differently or has a fault.

**Finish or skip the set-up before you connect a PC program** (NanoVNA-QT, for
example). The unit doesn't answer over USB while the set-up waits for you.

4. **Calibrate.** Main menu > Calibrate, pick a range, attach OPEN, SHORT and
   LOAD to PORT 1 as asked. Check it: with the LOAD on PORT 1, Antenna Check
   should read SWR 1.0.

## Updating

Settings > Firmware update (press twice), then step 2 with the new file. Your
calibrations and settings are kept, unless the release notes say the flash
layout changed.

## Screenshots over USB

```
python3 tools/screenshot.py /dev/ttyACM0 screen.png    # needs Pillow
```
