# Changelog

Versions are `V2-x.y`, each based on a DipStick release (DT-x.yz). DipStick's
own changes are in
[its changelog](https://github.com/HamRadioDude/NanoVNA-DipStick/blob/main/CHANGELOG-DT.md).

## V2-1.0

Brings the port up to DipStick **DT-2.01**, with the 2.0 features that
DipStick so far turns on for the H4 only. The files in `dt/` are DipStick's,
with three lines marked `PORT CHANGE` that go to DipStick with the V2 move.

New from DipStick 2.0:

- **PORT 2 screens** (Advanced): **Loss / Gain** through a cable, attenuator
  or amplifier; **Filter Check**, which tells band-pass, low-pass, high-pass
  and notch apart and finds the 3 dB edges; and **Choke Check**, common-mode
  rejection from 160 m to 2 m. They need one more calibration step,
  **THRU**: a short cable from PORT 1 to PORT 2, added to a range you have
  calibrated. Port: the V2 already corrects PORT 2 with a THRU (and with the
  leakage read at the OPEN and SHORT steps), so DipStick uses the V2's own
  correction. The THRU step's picture shows both ports on the side of your
  unit that the first-start set-up found.
- **Custom range**: type a start and an end, and it works like a band of
  your own. A TARGET typed outside the sweep now goes to the band that has
  it, or to a custom range around it, instead of being refused (#20).
- **Resonance marks** on the Smith and R + jX charts, and the resonance
  under the chart (#76 upstream).
- **Tune Mode** on a frequency no calibration covers now measures
  uncalibrated and says "NOT CALIBRATED HERE", instead of applying another
  range's calibration.
- **No trim advice while the best SWR is 10 or more** (#324 upstream): an
  antenna that matches nowhere reads "NO DIP", not a lengthen or shorten hint.
- Jog direction: rolling up raises values too, the same way it moves through
  lists (#16, fixed in DipStick 2.0).

Port changes:

- **The whole firmware is built for size** (`-Os`), with a smaller boot log:
  19.5 KB more room, which 2.0 needs. Sweeps take the same time on a real
  SAA-2N (measured on 2026-12-16 and 12-17), since the hardware sets their
  speed. The image is 171,896 of 180,224 bytes.
- About's "Community built" line is in DipStick's own bold font again, so
  `dt/dt_screens.c` matches DipStick's copy except for the THRU picture.
- Not in this version: DipStick's **Everything** calibration (1.5 to
  1000 MHz in one go). On the V2 its slot holds the 1 to 3 GHz range, so it
  needs a change in DipStick first.

- **Plus4 test build 6** (the `plus4` branch): the same DipStick 2.0 changes
  for the NanoVNA V2 Plus4, see [doc/PLUS4.md](doc/PLUS4.md). The Plus4 gets
  the touch crosses at the first start but not the two questions after them
  (its usual screen can't be turned, and the port side is worked out for the
  SAA-2N's case): the ports are drawn on the right, PORT 1 below, as seen on a
  real unit. 162,144 of 163,840 bytes.
- **Plus4 test build 7**: test 6 with a diagnostic on About. On bumbblebee's
  usual Plus4 screen, Settings > Screen still turned the picture upside down in
  test 6 (#4): the fix keys on the screen's ID, read at start. About now shows
  the three ID replies (two bytes each) and the pixel format chosen from them,
  e.g. `DT-2.01 · Plus4 t7 · 5480 8066 6600 18`, so the next build can tell the
  two screens apart on real bytes. Nothing else changes. 162,280 bytes.
- **Plus4 test build 8**: test 7 showed bumbblebee's usual Plus4 screen reads
  `FFFF FFFF FFFF` and gets 16-bit pixels, so test 5's Screen fix did run: it
  sent the same orientation as Normal (0x88). Yet the screen still came out
  mirrored top to bottom with red and blue swapped, as if it got 0x00. On that
  screen the orientation command is now sent only when it changes something
  (landscape and back), so Settings > Screen sends nothing there and stays at
  Normal. The ILI9488 is unchanged. About reads `Plus4 t8`. 162,280 bytes.
- **Plus4 release V2-1.0-plus4**: test build 8, with About reading
  `DT-2.01 · Plus4 ·` and the screen's ID bytes. Passed on both Plus4 screens
  (#4): bumbblebee's usual screen (Screen stays at Normal, Loss / Gain 0.0 dB)
  and KaJa0304's ILI9488 (Screen turns it, THRU, Loss / Gain 0 dB, Filter
  Check).
- **Plus4 test build 9**: Highspeedy's Plus4 says "OPEN read like a LOAD" at
  the SHORT step with the right parts on (#4). That check compares raw readings,
  and on the Plus4 the port's leakage is still in them; when it is as strong as
  the reflection, right parts look wrong (reproduced in the emulator). The SHORT
  step now only stops for the same part measured twice, and the LOAD step finds
  the other mix-ups. The emulator checks cover both. About reads `Plus4 t9`.
  162,088 bytes.
- **Plus4 release V2-1.1-plus4**: test build 9, with About reading
  `DT-2.01 · Plus4 1.1 ·` and the screen's ID bytes. Highspeedy's Plus4 now
  calibrates without the false warning, and KaJa0304's ILI9488 unit runs it with
  no change (#4). Calibrations are kept.

Tested on a real SAA-2N: the THRU step, Loss / Gain through a cable, the
PORT 2 screens, Custom range and Tune Mode. Calibrations, settings and saved
results from V2-0.9 are kept.

## V2-0.9

Still based on DipStick DT-1.17: these are port changes.

- **A short set-up at the first start.** Displays and touch panels are mounted
  differently from one SAA-2N to the next: on some, touch was mirrored, the jog
  ran backwards and Calibrate pointed at the wrong connector until each was
  changed by hand. Now the three touch crosses come up by themselves. Then you
  touch the text that is the right way up and push the jog up. That sets the
  screen, the jog's direction and the side where Calibrate shows the ports. It
  also runs after Settings > Touch calibration. Units that are already set up
  don't see it, and once skipped (press the jog in) it doesn't come back by
  itself. By KJ5HST (#22).
- **3.2 KB more room in flash.** About's "Community built" line is drawn in
  the regular small font, the change DipStick made for the H4 in DT-2.0
  (from our note on #225). Nothing else used the bold small font, so it
  drops out of the image: 167,736 bytes instead of 171,000. This is a
  one-line change to `dt/dt_screens.c`, marked in the file, the only place
  `dt/` differs from DipStick's copy.
- **When touch calibration refuses the crosses, it shows what the panel
  read.** "Not clear, again" now lists "Last try read:" with the readings at
  each of the three crosses. A photo of that screen tells a panel that reads
  differently from one with a fault: on #18 it showed one direction barely
  changing, which the factory firmware's own touch test then confirmed as
  hardware.

Tested on a real SAA-2N: the first-start set-up from Settings > Touch
calibration, a refused try with its readings, touch, the jog and Antenna
Check. Calibrations and settings from V2-0.8 are kept.

## V2-0.8

Brings the port up to DipStick DT-1.17. The files in `dt/` are again exact
copies of DipStick's. This is the same firmware, byte for byte, as the V2_2
folder proposed to DipStick in
[pull request #225](https://github.com/HamRadioDude/NanoVNA-DipStick/pull/225).

- **A new band no longer shows the previous band's sweep** in Antenna Check
  and Tune Mode. Port: the V2 restarts its measurement when the range changes
  but kept the old range's queued readings, so these are now dropped, and a
  sweep only counts once it started after the change.
- **"This band only" asks before replacing another band's calibration**, and
  picks a free slot first.
- **Calibrate refuses a calibration whose OPEN and SHORT read alike.**
- **ADS-B 978 and 1090 MHz** are in the band list, under Other services.
- Long numbers no longer overrun their space on the impedance, band-edge,
  Saved Results and COMPARE screens. On Saved Results the armed DELETE key
  reads CONFIRM.
- Port: the menus and analyzer are built for size, as DT-1.17 would otherwise
  leave 240 bytes of the 176 KB free. Sweeping and drawing are unchanged.
- **Plus4 test build 2** (this branch): the same DT-1.17 changes for the NanoVNA
  V2 Plus4, see [doc/PLUS4.md](doc/PLUS4.md). The calibration wizard now shows
  where PORT 1 is: the lower connector on the right, with the screen upright,
  as seen on a real unit.
- Not changed: with nothing connected, BAND EDGES can show a very large number.

Tested on a real SAA-2N: band changes, calibration and Antenna Check.

## V2-0.7

Brings the port up to DipStick DT-1.16. The files in `dt/` are again exact
copies of DipStick's.

**Some keys have moved.** MENU or BACK is now always the last key, at the
bottom right, and the main action is just left of it. Holding the push still
goes back.

- **Type an exact TARGET in Antenna Check:** tap the boxed TARGET, type the
  frequency and press kHz or MHz. RESET puts it back to the MODE's frequency.
- **The SWR Chart is back on the main menu**, after Tune Mode. Advanced keeps
  the Smith and R + jX charts and Coax Test, and now sits above Settings. A
  chart goes back to the menu it was opened from.
- The rating is five squares in place of the stars. What earns each one is
  unchanged.
- A touch that never lifts no longer freezes the screen: the wait after a tap
  gives up after 2 seconds.
- Settings > Touch calibration says to use the stylus or a fingernail.
- Port: the touch calibration turns the screen to landscape and back itself,
  which DipStick now leaves to the firmware under it.
- README: in Antenna Check, pressing the jog in picks the next MODE. It said
  main menu.
- Not changed: with nothing connected, BAND EDGES can show a very large number.
- Tested in the emulator: menus, the new key positions, the typed TARGET (kHz,
  MHz, RESET, BACK, and a frequency outside the band), touch calibration and
  the rescue keys. Then run on a real 4" SAA-2N, where everything worked.
- `build-saa2n.sh` works from a fresh clone. It failed before on a missing
  generated header (`libopencm3/stm32/f1/nvic.h`).

## V2-0.6

A new touch calibration, after reports that touch stayed off on some SAA-2N
units even after calibrating (issue #3). DipStick itself is unchanged, DT-1.14.

- **The finger lifting no longer spoils the calibration.** The old routine
  kept reading the panel until the touch ended and saved the last reading. A
  reading taken during the lift can be garbage, and then every touch was off.
  Now the point is the average of eight readings from the start of the touch.
- **Three crosses, 40 pixels in from the corners**, instead of two marks in
  the corners themselves, which are hard to reach at the edge of the case.
- **It notices a touch panel whose X and Y are swapped**, and corrects for it.
- A touch that is too short is ignored, and if the crosses were clearly missed
  it asks again instead of saving. Press the jog in to cancel and keep the old
  calibration.
- Touch accuracy after calibrating is better: rounding could be up to 8 pixels
  off, now 2.
- Documentation: the order for a first start (Screen, Jog direction, Touch,
  Calibrate), and the 3" SAA-2 and NanoVNA-F V2 listed as not supported.
- Tested in the emulator with normal, mirrored and swapped touch panels
  (`tools/emu/emu_touchcal.py`), and on the unit: flashed over V2-0.5 with
  calibration and settings kept, and the new touch calibration works.

## V2-0.5

Brings the port up to DipStick DT-1.14. The files in `dt/` are again exact
copies of DipStick's; no port changes were needed.

- A shorter main menu: Antenna Check, Multi-band Scan, Tune Mode, Cable Check,
  Saved Results, Calibrate, Settings and a new **Advanced** menu. The SWR,
  Smith and R + jX charts and Coax Test moved under Advanced. Hold the push
  in one of them to go back to Advanced, and again for the main menu.
- The help line under the main menu shows again.
- Calibration: a correct kit is no longer rejected on a unit with a weak
  signal near 1 GHz (DipStick issue #72). The SHORT step warns only when the
  parts are clearly wrong; otherwise the LOAD step catches a LOAD fitted at
  the OPEN step ("OPEN and LOAD match", REDO OPEN).
- ITU Region 1 60 m spans the UK allocation, 5.2585 to 5.4065 MHz.
- DipStick's fix for `capture` hanging the H4 (issue #80) is in its own
  `main.c`, which the port does not use. The port cannot hit that hang: the V2
  firmware has no threads, and a USB command (screenshot included) runs only
  between screen updates.
- Tested on the unit (flashed over V2-0.4, calibration and settings kept):
  the new main menu and help line, Advanced opening each chart and Coax
  Test, holding the push back to Advanced and then the main menu,
  calibration with a correct kit (no warning), and a LOAD at the OPEN step
  (caught).

## V2-0.4

Brings the port up to DipStick DT-1.13. All of DipStick's files in `dt/` are
now exactly DipStick's: the port-picture hook (`DT_HOST_PORT_ARROW`) was merged
upstream as PR #21, so the port no longer changes any of them.

- Calibration: a wrong part is judged by its shape, not its strength, so it is
  caught on every band (DipStick issue #45). The OPEN step is no longer judged
  alone; a wrong part there shows up at the SHORT step.
- Touch calibration started by a tap waits for the finger to lift first, so it
  no longer takes that tap as its first corner (DipStick issue #19).
- Antenna Check with no dip says NO DIP: broadband antenna, dummy load or
  lossy coax.
- V2 wording from DipStick: the first-time help says no reading can be trusted
  until calibrated (the V2 has no built-in starter calibrations), no SD card
  paragraph, and a typed frequency over the limit says "Too high for this unit".
- Port: `touch_check()` now answers NONE when nothing touches the screen and
  RELEASED once on the lift, as on the H4. DT-1.13 waits for NONE after every
  tap; the old answer (RELEASED for as long as the screen was untouched) would
  have frozen the screen after the first tap.
- Tested on the unit (flashed over V2-0.3, calibration and settings kept):
  taps, Touch calibration started by a tap, the calibration wizard's
  wrong-part check (a LOAD at the OPEN step), NO DIP with an open port, and
  About showing DT-1.13.

## V2-0.3 (first full release)

- Settings > Firmware update now shows a FIRMWARE UPDATE screen before it
  starts the bootloader, and the screen stays up in the bootloader. Before,
  the screen froze on Settings ("press again"), which looked as if nothing had
  happened. The bootloader was in fact running.
- Calibration wizard: the picture shows the SAA-2N's ports, on the right-hand
  long side, with the arrow on PORT 1, the lower one.
- INSTALL: what the screen shows in the bootloader for each way in (white
  after a jog-held power-on). None of them is a failure.
- Tested on the unit (flashed over V2-0.1, calibration and settings kept):
  the update screen, the port picture, Antenna Check with the MODE row.

## V2-0.2 (test release)

Brings the port up to DipStick DT-1.08. DipStick's own files now come straight
from DipStick, where the V2 changes are a build option (`DT_V2`, merged
upstream as PR #14).

- Antenna Check MODE: pick CW, DIGITAL, SSB, AM or FM and the target snaps to
  the middle of that slice of the IARU band plan. Push the jog or tap MODE to
  step through the modes, tap TARGET to recenter. (Contributed to DipStick by
  whelgeson.)
- Settings > ITU region: Region 1, 2 or 3 band plans for the MODE targets and
  for band edges that differ by region (160m, 80m, 40m, 2m, 70cm). Region 2
  (the Americas) by default, which is how V2-0.1 behaved.
- Calibrated page: long band names fit their box.
- About shows DT-1.08.
- Updating from V2-0.1 keeps your calibrations and settings: the flash layout
  is unchanged.
- Checked in the emulator (screens, ITU setting, power-on rescue, bootloader).
  Not yet tested on the unit.

## V2-0.1 (test release)

First port of DipStick DT-1.07 to the NanoVNA V2_2, tested on a Zeenko SAA-2N.

- DipStick's screens and analysis on the V2 firmware, in portrait.
- Calibration presets: HF all bands, VHF/UHF, LoRa/33cm, and new 1 to 3 GHz;
  "This band only". Five slots.
- Upright on the SAA-2N by default; touch calibration from Settings.
- Firmware update from Settings, over USB (register 0xEF), or by holding the
  jog in or right at power-on (the SAA-2N's power-on bootloader can't connect
  over USB).
- Screenshots over USB send the portrait frame (320 x 480).
- Not on the V2: SD card backup, brightness, generator chip setting, built-in
  starter calibrations.
- Tested on the unit: touch calibration, calibration wizard, SWR 1.0 on the
  LOAD. Not yet tested on a real antenna or coax: Antenna Check on an antenna,
  Tune Mode, Cable Check, Coax Test, Saved Results.
