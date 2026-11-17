assign = 0x19b5e50;
logprint = 0x19cba40;
SECTIONS { . = 0x1e10000; .text : { *(.text.entry) *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.eh_frame*) *(.note*) } }
