EXTERN(vector_table)
ENTRY(reset_handler)
MEMORY
{
	/* the last 1K belongs to NanoRFE's own code */
	ram (rwx) : ORIGIN = 0x20000000, LENGTH = 47K

	/*
	256KB flash total. DipStick layout for the NanoVNA V2 Plus4:
	32KB reserved at the start for NanoRFE's bootloader and measurement code,
	app 0x08008000-0x0802FFFF, then DipStick results 2K, config 2K, 5 x 12K slots.
	*/
	rom (rx) : ORIGIN = 0x08008000, LENGTH = 0x28000
}
SECTIONS
{
 .text : {
  *(.vectors)
  . = ALIGN(2048);
  *(.start*)
  KEEP (*(.start))
  . = ALIGN(2048);
  *(.text*)
  . = ALIGN(4);
  *(.rodata*)
  . = ALIGN(4);
 } >rom

 .preinit_array : {
  . = ALIGN(4);
  __preinit_array_start = .;
  KEEP (*(.preinit_array))
  __preinit_array_end = .;
 } >rom

 .init_array : {
  . = ALIGN(4);
  __init_array_start = .;
  KEEP (*(SORT(.init_array.*)))
  KEEP (*(.init_array))
  __init_array_end = .;
 } >rom

 .fini_array : {
  . = ALIGN(4);
  __fini_array_start = .;
  KEEP (*(.fini_array))
  KEEP (*(SORT(.fini_array.*)))
  __fini_array_end = .;
 } >rom

 .fini : {
  KEEP (*(.fini))
 } >rom

 .ARM.extab : {
  *(.ARM.extab*)
 } >rom

 .ARM.exidx : {
  __exidx_start = .;
  *(.ARM.exidx*)
  __exidx_end = .;
 } >rom

 . = ALIGN(4);
 _etext = .;

 .data : {
  _data = .;
  *(.data*)
  . = ALIGN(4);
  _edata = .;
 } >ram AT >rom

 _data_loadaddr = LOADADDR(.data);
 .bss : {
  *(.bss*)
  *(COMMON)
  . = ALIGN(4);
  _ebss = .;
 } >ram

 /DISCARD/ : { *(.eh_frame) }

 . = ALIGN(4);
 end = .;
}

PROVIDE(_stack = ORIGIN(ram) + LENGTH(ram));
