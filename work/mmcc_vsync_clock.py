"""Virtual27MHz PXO VSYNC clock gate, not display/frame synchronization.

clock-8960.c maps MISC_CC bit6 and vector B0x1cc halt bit22. Only PXO source
selection0 at MISC_CC2 bit13 is supported. No frame or IRQ events are produced.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class VsyncClock(RotAhbClock):
 control_offset=0x58
 status_offset=0x1cc
 enable_mask=1<<6
 halt_mask=1<<22
 def __init__(self,registers,clock,parent_available=True):
  self.registers=registers;super().__init__(clock,parent_available,1000);self.record['scope']=__doc__
 def settle(self):
  if self.registers[0x5c]&(1<<13):raise RuntimeError('Unmodeled VSYNC source selection')
  super().settle()
