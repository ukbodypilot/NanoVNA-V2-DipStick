# Firmware emulator

Runs the real firmware image (`binary.bin` + `binary.elf`) on a PC in
[Unicorn](https://www.unicorn-engine.org/): DipStick's screens, the start-up
keys, the V2 bootloader, touch calibration, and (Plus4) the whole main loop
with a stand-in for the measurement code. No hardware needed.

```
python3 -m venv emu && emu/bin/pip install -r tools/emu/requirements.txt
emu/bin/python tools/emu/check.py binary.bin binary.elf
```

`check.py` runs every check and compares the screens with the reference
fingerprints in `golden-*.txt`. The scripts and their steps are described in
[doc/BUILDING.md](../../doc/BUILDING.md#the-emulator).
