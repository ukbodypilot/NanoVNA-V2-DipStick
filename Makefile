# paths to libraries
MCULIB         ?= mculib
OPENCM3_DIR    ?= libopencm3
BOOTLOAD_PORT       ?= /dev/ttyACM0

# device config
BOARDNAME       ?= board_v2_plus4
EXTRA_CFLAGS	?= -DDISPLAY_ST7796

DEVICE          = gd32f303cc_nofpu

OBJS += $(BOARDNAME)/board.o \
    Font5x7.o \
    Font7x13b.o \
    command_parser.o \
    common.o \
    fft.o \
    flash.o \
    gain_cal.o \
    gitversion.hpp \
    globals.o \
    ili9341.o \
    main2.o \
    numfont20x22.o \
    plot.o \
    sin_rom.o \
    stream_fifo.o \
    synthesizers.o \
    ui.o \
    uihw.o \
    vna_measurement.o \
    xpt2046.o \
    $(NULL)

# DipStick UI (SAA-2N build, see build-saa2n.sh): DT=1
ifeq ($(DT),1)
OBJS += dt/dt_gfx.o dt/dt_fonts.o dt/dt_screens.o dt/dt_core.o dt/dt_host.o dt/dt_v2stubs.o
CPPFLAGS += -DDT_V2 -DDT_HOST_PORT_ARROW -Idt
# DipStick 2.0's features, which upstream builds on the H4 only until each has run on a unit.
# Set here, not in dt_host.h: dt_screens.c sees only dt_screens.h, and the switches change the
# screens' shared structures, so every file has to be built with the same set.
DT_FEATURES ?= -DDT_CUSTOM_RANGE -DDT_TUNE_UNCAL -DDT_RES_MARK -DDT_ADVICE_GATE -DDT_S21 -DDT_CHOKE_JIG
CPPFLAGS += $(DT_FEATURES)
# The menus and analyzer are built for size, which frees almost 9 KB. Sweeping and drawing stay at -O2.
dt/dt_core.o: CPPFLAGS += -Os
# DipStick replaces the stock UI and graph: leave them out (dt_v2stubs.cpp)
OBJS := $(filter-out ui.o plot.o,$(OBJS))
endif

OBJS	+= \
	$(MCULIB)/dma_adc.o \
	$(MCULIB)/dma_driver.o \
	$(MCULIB)/fastwiring.o \
	$(MCULIB)/message_log.o \
	$(MCULIB)/printf.o \
	$(MCULIB)/si5351.o \
	$(MCULIB)/usbserial.o

# OPT: -O2 by default; the SAA-2N DipStick build passes -Os (build-saa2n.sh), which frees
# about 19 KB. Sweep timing is set by the hardware: -Os measured the same on a real SAA-2N.
OPT            ?= -O2
CFLAGS         += $(OPT) -g
CPPFLAGS       += $(EXTRA_CFLAGS) $(OPT) -g -ffast-math -fstack-protector-strong -I$(BOARDNAME) -I$(MCULIB)/include -DMCULIB_DEVICE_STM32F103 -DSTM32F103 -DSTM32F1 -D_XOPEN_SOURCE=600
CPPFLAGS       += -Wall -Wno-unused-function -Werror=implicit-fallthrough
# CPPFLAGS      += -DDISPLAY_ST7796
CPPFLAGS       +=  -ffunction-sections -fdata-sections
# C++ only flags, CPP is used for both C++ and C files
CXXFLAGS       += --std=c++17 -fno-exceptions -fno-rtti

# safe g++ flags
CPPFLAGS       += -funsigned-char -fwrapv -fno-delete-null-pointer-checks -fno-strict-aliasing

LDFLAGS        += -static -nostartfiles -Wl,--exclude-libs,libssp -Wl,--print-memory-usage
LDFLAGS        += -Wl,--gc-sections
LDLIBS         += -Wl,--start-group -lgcc -lnosys -Wl,--end-group -lm

GITVERSION      = "$(shell git log -n 1 --pretty=format:"git-%ad%h" --date=format:"%Y%m%d-")"
GITURL          = "$(shell git config --get remote.origin.url)"

# This is needed for the included genlink-config.mk to work properly
LIBNAME         = opencm3_$(genlink_family)
OPENCM3_LIB     = $(OPENCM3_DIR)/lib/lib$(LIBNAME).a

include $(OPENCM3_DIR)/mk/genlink-config.mk
include $(OPENCM3_DIR)/mk/gcc-config.mk

LDSCRIPT=./gd32f303cc_with_bootloader_plus4.ld

.PHONY: dist-clean clean all

all: $(OPENCM3_LIB) binary.elf binary.hex binary.bin

$(OPENCM3_LIB):
	$(MAKE) -C $(OPENCM3_DIR)

gitversion.hpp: .git/HEAD .git/index
	echo "#define GITVERSION \"$(GITVERSION)\"" > $@
	echo "#define GITURL \"$(GITURL)\"" >> $@

clean:
	$(Q)$(RM) -rf binary.* *.o $(BOARDNAME)/*.o dt/*.o

dist-clean: clean
	make -C $(OPENCM3_DIR) clean

flash: binary.hex
	./st-flash --reset --format ihex write binary.hex

bootload_firmware dfu: binary.bin
	python3 bootload_firmware.py --file $< --serial $(BOOTLOAD_PORT)

include $(OPENCM3_DIR)/mk/genlink-rules.mk
include $(OPENCM3_DIR)/mk/gcc-rules.mk
