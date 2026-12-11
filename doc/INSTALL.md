# Installing DipStick on a NanoVNA V2_2 / SAA-2N

## Before you start

- **What you lose:** your saved calibrations and the touch calibration. That
  is everything a V2_2 stores. There is no factory data in the flash, so
  nothing needs backing up: you recalibrate with the kit that came with the
  unit (about a minute per range).
- **Your way back:** keep a copy of your unit's factory firmware. For the
  SAA-2N, Zeenko publishes it on [zeenko.tech](https://zeenko.tech/); flash it
  the same way as below to go back.
- **You need:** a USB cable, Python 3 with `pyserial` (`pip install pyserial`),
  and `bootload_firmware.py` from this repository. Tested from Linux; macOS
  should work the same. On Windows the script needs a small change (it uses
  the Unix-only `tty` module), or use another V2 flashing tool.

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
Windows: "Device Descriptor Request Failed"). Starting it from a running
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

**Don't switch the unit off while it flashes.** If only the USB connection
drops, the unit should still be in the bootloader: plug back in and run the
same command again. If the power goes off partway, the half-written image may not
start, and on the SAA-2N the jog-left power-on bootloader can't connect over
USB (see above), so recovery would then need an SWD programmer. The jog
in/right rescue lives inside the firmware image, so it only helps once a
complete image is on the unit.

## 3. First start

Use the jog (or the buttons) until touch is calibrated: push to move, press in
to select, hold in to go back.

1. **Screen.** DipStick is portrait only, with the ports on the left or the
   right. If the picture is upside down, or you want the ports on the other
   side, Settings > Screen > CHANGE turns it by 180 degrees.
2. **Jog direction.** If the selection moves the wrong way, Settings > Jog
   direction.
3. **Touch.** Settings > Touch calibration. This screen is drawn in landscape,
   whatever the Screen setting: turn the unit so the text reads the right way
   up and touch each cross where it is drawn. From V2-0.6 there are three
   crosses, a little in from the corners; before that, two marks in the
   corners. A stylus or fingernail is more exact than a fingertip. (The touch
   calibration from the factory firmware doesn't carry over.)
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
