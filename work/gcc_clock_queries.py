"""Finite read-only disabled NS/MD scenario from cached clock-8960.c definitions.

These zero initial fields are explicit virtual inputs, not physical reset values.
No PLL lock, halt status, output enable or transfer completion is implemented.
"""
REGISTERS={0x2924:'USB_HSIC_XCVR_FS_MD',0x2928:'USB_HSIC_XCVR_FS_NS'}
for n in (1,3,4):
 base={1:0x2900,3:0x3700,4:0x3720}[n]
 REGISTERS.update({base+8:f'USB_HS{n}_XCVR_FS_MD',base+12:f'USB_HS{n}_XCVR_FS_NS'})
for n in (1,2):
 base=0x2960+0x20*(n-1)
 REGISTERS.update({base+4:f'USB_FS{n}_XCVR_FS_MD',base+8:f'USB_FS{n}_XCVR_FS_NS'})
for n in range(1,6):
 base=0x2820+0x20*(n-1)
 REGISTERS.update({base+8:f'SDC{n}_APPS_MD',base+12:f'SDC{n}_APPS_NS'})
for n in range(1,13):
 base=0x29c0+0x20*(n-1)
 for delta,kind in [(8,'QUP_APPS_MD'),(12,'QUP_APPS_NS'),(16,'UART_APPS_MD'),(20,'UART_APPS_NS')]:REGISTERS[base+delta]=f'GSBI{n}_{kind}'
ADDITIONS={0x2e80:'PRNG_CLK_NS',0x36c0:'CE3_CLK_SRC_NS',0x2cc0:'PDM_CLK_NS',0x2dc0:'RINGOSC_NS',0x270c:'TSIF_REF_CLK_MD',0x2710:'TSIF_REF_CLK_NS',0x2c08:'SATA_CLK_SRC_NS',0x3860:'PCIE_ALT_REF_CLK_NS'}
for n in range(3):ADDITIONS.update({0x2d00+0x20*n:f'GP{n}_MD',0x2d24+0x20*n:f'GP{n}_NS'})
assert not set(ADDITIONS)&set(REGISTERS)
REGISTERS.update(ADDITIONS)
