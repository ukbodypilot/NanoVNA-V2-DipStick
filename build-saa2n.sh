#!/bin/bash
# Build the SAA-2N (Zeenko NanoVNA V2_2, 4" ST7796) firmware.
#   ./build-saa2n.sh          DipStick build (DT=1), new 5 x 12K slot layout
#   ./build-saa2n.sh plus4    DipStick test build for the NanoVNA V2 Plus4 (or ./build-plus4.sh)
#   ./build-saa2n.sh stock    stock V2 UI, original 7 x 18K slot layout
# Output: binary.bin, linked at 0x08004000, Plus4 0x08008000 (checked below).
set -euo pipefail
cd "$(dirname "$0")"
MODE=${1:-dt}
COMMON="-DSWEEP_POINTS_MAX=201 -DDISPLAY_ST7796"
BOARD=board_v2_2; BASE=08004000
DT_FLAGS="-DSAVEAREA_MAX=5 -DSAVEAREA_BYTES_CFG=12288 -DAPP_FLASH_END=0x08030000 -DMESSAGELOG_SIZE=256"
if [ "$MODE" = stock ]; then
  LD=./gd32f303cc_with_bootloader.ld
  FLAGS="$COMMON -DDEFAULT_UI_OPTIONS=1 -DSAVEAREA_MAX=7"; DT=0
elif [ "$MODE" = plus4 ] || [ "$MODE" = plus4rgb666 ]; then
  LD=./gd32f303cc_with_bootloader_plus4_dt.ld
  BOARD=board_v2_plus4; BASE=08008000
  FLAGS="$COMMON $DT_FLAGS -DDT_PLUS4"; DT=1; OPT=-Os
  if [ "$MODE" = plus4rgb666 ]; then FLAGS="$FLAGS -DDISPLAY_RGB666"; else FLAGS="$FLAGS -DDISPLAY_RGB666_AUTO"; fi
else
  LD=./gd32f303cc_with_bootloader_saa2n.ld
  FLAGS="$COMMON -DDEFAULT_UI_OPTIONS=1 $DT_FLAGS"; DT=1; OPT=-Os
fi
# libopencm3: its top Makefile mis-quotes SRCLIBDIR under make 4.4, build it directly
# The gd32 headers include the stm32/f1 interrupt list, which is generated and
# not built for this target: a fresh clone fails without it.
[ -f libopencm3/include/libopencm3/stm32/f1/nvic.h ] || \
  make -C libopencm3 include/libopencm3/stm32/f1/irq.json.genhdr
for t in gd32/f3_nofpu; do
  [ -f libopencm3/lib/libopencm3_gd32f3_nofpu.a ] || make -C libopencm3 SRCLIBDIR="$PWD/libopencm3/lib" TARGETS="$t"
done
make clean >/dev/null
LOG=build.log
# -o $LD: never let libopencm3's genlink rule regenerate (overwrite) the linker script
make -j3 -o "$LD" OPT="${OPT:--O2}" BOARDNAME=$BOARD EXTRA_CFLAGS="$FLAGS" LDSCRIPT="$LD" DT=$DT >"$LOG" 2>&1 || { grep -E "error|Error" "$LOG" | head -30; exit 1; }
grep -E "warning:" "$LOG" | grep -v "move.h" | sort -u | head -20 || true
grep -A2 "Memory region" "$LOG"
git diff --quiet -- "$LD" || { echo "linker script was modified!"; exit 1; }
VT=$(arm-none-eabi-nm binary.elf | awk '$3=="vector_table"{print $1}')
[ "$VT" = "$BASE" ] || { echo "vector_table at $VT, expected $BASE"; exit 1; }
echo "OK: $MODE build, vector_table 0x$VT, $(stat -c %s binary.bin) bytes"
