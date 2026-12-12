"""Finite disabled/PXO/no-MND programming, not clock activation or status.

Static block register identities follow clock-8960.c. Only zero MD and NS0
plus an unused M/N reset pulse are accepted while CC root/branch is disabled.
VCODEC additionally permits its inactive-bank reset and bank selector.
"""
BLOCKS={'tv':(0xec,0xf0,0xf4),'ijpeg':(0x98,0x9c,0xa0),'csi0':(0x40,0x44,0x48),'csi1':(0x24,0x28,0x10),'csi2':(0x22c,0x230,0x234),'cam0':(0x140,0x144,0x148),'cam1':(0x154,0x158,0x15c),'cam2':(0x220,0x224,0x228),'csi_timer':(0x160,0x164,0x168)}
MASKS={off:mask for cc,md,ns in BLOCKS.values() for off,mask in ((cc,0),(md,0),(ns,0x80))}
MASKS.update({0xfc:0,0x128:0,0x100:0xc0000000})
OFFSETS=set(MASKS)|{0xf8}
def validate(registers,offset,value):
 if offset in (0xfc,0x128,0x100,0xf8):
  cc=registers[0xf8]
  if cc&5:raise RuntimeError('VCODEC default programming requires disabled root/branch')
  if offset==0x100 and value&(1<<(31-((cc>>13)&1))):raise RuntimeError('VCODEC reset must target the inactive bank')
  return
 for cc,md,ns in BLOCKS.values():
  if offset in (cc,md,ns):
   if registers[cc]&5:raise RuntimeError('Default multimedia programming requires a disabled root/branch')
   return
 raise RuntimeError('Unlisted disabled configuration')
