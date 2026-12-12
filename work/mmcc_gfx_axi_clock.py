"""8930 GFX3D AXI branch: MAXI_EN5 bit12, halt vector J bit12.

Layout: clock-8960.c gfx3d_axi_clk_8930, reset AXI bit16. Available
shared virtual AXI parent and1us gate transition are simulation assumptions.
Only gate/halt state is modeled; no GPU engine, DMA or command completion.
"""
from mmcc_rot_ahb_clock import RotAhbClock
class GfxAxiClock(RotAhbClock):
 control_offset=0x244;status_offset=0x240;enable_mask=1<<12;halt_mask=1<<12
 reset_mask=1<<16
 reset_offset=0x208
 def __init__(self,registers,clock,parent_available=True):
  self.registers=registers;self.axi_parent_available=parent_available
  super().__init__(clock,parent_available);self.record['scope']=__doc__
 def settle(self):
  available=self.axi_parent_available and not bool(self.registers[self.reset_offset]&self.reset_mask)
  if available!=self.parent_available:
   self.parent_available=available;self.pending=True;self.deadline=self.clock()+self.delay
  super().settle()

class VcodecAxiClock(GfxAxiClock):
 """clock-8960.c vcodec_axi_clk: MAXI bit19, haltE bit3, AXI resets4/5/7.

 Shared available virtual AXI input and1us gate timing are declared assumptions.
 No video codec, bus transfer or engine completion is implemented.
 """
 control_offset=0x18;status_offset=0x1d8;enable_mask=1<<19;halt_mask=1<<3
 reset_mask=(1<<4)|(1<<5)|(1<<7)
 def __init__(self,registers,clock,parent_available=True):
  super().__init__(registers,clock,parent_available);self.record['scope']=self.__doc__

class VcodecAxiAClock(VcodecAxiClock):
 """Video AXI-A latch, MAXI4 bit25/haltI bit26. Available virtual AXI input;
 Linux software clock dependencies are not claimed as modeled engine state.
 """
 control_offset=0x114;status_offset=0x1e8;enable_mask=1<<25;halt_mask=1<<26;reset_mask=0

class VcodecAxiBClock(VcodecAxiClock):
 """Video AXI-B latch, MAXI4 bit23/haltI bit25. Available virtual AXI input;
 no video processing or transfers are supplied by the gate status.
 """
 control_offset=0x114;status_offset=0x1e8;enable_mask=1<<23;halt_mask=1<<25;reset_mask=0

class AuxAxiClock(GfxAxiClock):
 """Finite clock-8960.c AXI gate profiles; explicit available virtual parent.
 No JPEG, memory-controller or graphics processing/transfer completion.
 """
 PROFILES={'ijpeg':(0x18,21,4,0x208,1<<14),'imem':(0x18,22,7,0x210,1<<10),'gmem':(0x18,24,6,0x208,0),'jpegd':(0x18,25,5,0x208,0),'vpe':(0x20,26,1,0x208,1<<15),'rot':(0x20,24,2,0x208,1<<6),'vfe':(0x18,18,0,0x208,1<<9)}
 def __init__(self,name,registers,clock):
  self.control_offset,enable,halt,self.reset_offset,self.reset_mask=self.PROFILES[name]
  self.status_offset=0x1d8;self.enable_mask=1<<enable;self.halt_mask=1<<halt
  super().__init__(registers,clock);self.record.update(scope=self.__doc__,profile=name)
