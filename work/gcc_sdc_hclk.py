"""SDC1..5 bus gates, no SD controller/transfer model.

clock-8960.c: CTL2820+20*n enable4/HWCG6, DFAB2fc8 halt11..7.
Virtual upstream bus is declared available; 1us synthetic gate latency.
No physical phone clock availability or effective rate is inferred.
"""
CONTROLS={0x2820+0x20*n:11-n for n in range(5)}
class SdcHclk:
 def __init__(self,registers,clock):
  self.registers=registers;self.clock=clock;self.deadlines={o:0 for o in CONTROLS};self.running={o:False for o in CONTROLS};self.parent_available=True
  self.record=dict(scope=__doc__,upstream_available=True,gate_latency_ns=1000,running=self.running,deadlines=self.deadlines)
 def owns(self,off):return off in CONTROLS or off==0x2fc8
 def settle(self):
  for off in CONTROLS:
   if self.clock()>=self.deadlines[off]:self.running[off]=bool(self.registers[off]&0x10 and self.parent_available)
   if not self.parent_available:self.running[off]=False
 def write(self,off,value):
  if off not in CONTROLS or value&~0x50:raise RuntimeError('Unsupported SDC HCLK field or status write')
  self.settle()
  if (value^self.registers[off])&0x10:self.deadlines[off]=self.clock()+1000
  self.registers[off]=value
 def read(self,off):
  self.settle()
  if off in CONTROLS:return self.registers[off]
  if off==0x2fc8:return 0xffffffff^sum(1<<bit for o,bit in CONTROLS.items() if self.running[o])
  raise RuntimeError('Unsupported SDC HCLK register')
