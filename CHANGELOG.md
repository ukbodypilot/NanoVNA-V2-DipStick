# Changelog

Versions are `V2-x.y`, each based on a DipStick release (DT-x.yz). DipStick's
own changes are in
[its changelog](https://github.com/HamRadioDude/NanoVNA-DipStick/blob/main/CHANGELOG-DT.md).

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
