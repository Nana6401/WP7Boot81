"""APCS GCC0x28 L2 auxiliary source selection latch.
acpuclock-8960.c scalable[L2].aux_clk_sel identifies offset0x28;
init_clock_sources writes3 to select PLL8. Donor also writes0/1 in its
source policy. These are configuration latches only: no PLL lock, CPU rate,
power transition, IRQ, RPM acknowledgement or clock completion is asserted.
"""
class L2AuxSelect:
 def __init__(self):self.value=0;self.record=dict(scope=__doc__,value=0,origin='Explicit virtual initial0 before first guest access',writes=0)
 def read(self,size):
  if size!=4:raise RuntimeError('L2 AUX select width')
  return self.value
 def write(self,size,value):
  if size!=4 or type(value) is not int or value not in (0,1,3):raise RuntimeError('Unsupported L2 AUX selection')
  self.value=value;self.record.update(value=value,writes=self.record['writes']+1)
