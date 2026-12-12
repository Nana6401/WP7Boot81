"""SDC APPS 8-bit fractional clocks; no SD commands, data or DMA.

clock-8960.c CLK_SDC: NS root11, branch9, MND8, reset7, mode6:5,
divider4:3, source2:0, inverted N-M23:16; MD M23:16/inverted N7:0.
Virtual sources PXO27MHz, existing voted PLL8, ground. Gate delay1us.
"""
NS={0x282c+0x20*n:6-n for n in range(5)}
MD={o-4:o for o in NS}
class SdcApps:
 def __init__(self,registers,clock,pll8=None):
  self.registers=registers;self.clock=clock;self.pll8=pll8;self.pxo_available=True
  self.deadlines={o:0 for o in NS};self.running={o:False for o in NS};self.rates={}
  self.record=dict(scope=__doc__,running=self.running,deadlines=self.deadlines,rates=self.rates)
 def owns(self,o):return o in NS or o in MD
 def decode(self,ns,md):
  source=ns&7
  if source not in (0,3,5):raise RuntimeError('Unsupported SDC APPS source')
  hz=27000000 if source==0 and self.pxo_available else 0
  if source==3 and self.pll8 is not None:hz=384000000 if self.pll8.status()&0x10000 else 0
  div=((ns>>3)&3)+1;m=1;n=1
  if ns&0x100:
   m=(md>>16)&255;n=(m+(~(ns>>16)&255))&255
   if ns&0x60!=0x40 or not 0<m<=n or ((~md)&255)!=n:raise RuntimeError('Invalid SDC APPS MND encoding')
  return hz*m,div*n
 def settle(self):
  for o in NS:
   ns=self.registers[o];num,den=self.decode(ns,self.registers[o-4]);requested=ns&0xa00==0xa00 and not ns&0x80
   if not num:self.running[o]=False
   elif self.clock()>=self.deadlines[o]:self.running[o]=bool(requested)
   self.rates[o]=dict(numerator=num,denominator=den)
 def read(self,o):self.settle();return self.registers[o]
 def write(self,o,value):
  if not self.owns(o) or value&~(0x00ff00ff if o in MD else 0x00ff0bff):raise RuntimeError('Unsupported SDC APPS fields')
  ns_off=MD.get(o,o);old=self.registers[ns_off];md=self.registers[ns_off-4];ns=value if o in NS else old
  if old&0xa00==0xa00 and ns&0xa00==0xa00 and not ns&0x80:
   if o in MD and value!=md or o in NS and ((old^value)&0x00ff01ff):raise RuntimeError('Cannot reprogram running SDC APPS source/MND')
  self.decode(ns,value if o in MD else md)
  self.settle();self.registers[o]=value
  if o in NS and (old^value)&0xa80:self.deadlines[o]=self.clock()+1000
 def halt_bits_clear(self):
  self.settle();return sum(1<<bit for o,bit in NS.items() if self.running[o])
