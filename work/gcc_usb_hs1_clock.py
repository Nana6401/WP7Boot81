"""USB HS1 8-bit M/N clock, MD2908/NS290c, DFAB halt bit0.

clock-8960.c CLK_USB_HS/F_USB: root11/branch9/MND8/reset7, PLL8 source3.
The reference60MHz profile is384MHz*5/32.1us gate timing is virtual;
this clock model supplies no PHY, controller reset or USB transaction result.
"""
from gcc_sdc_apps import SdcApps
class UsbHs1Clock(SdcApps):
 def __init__(self,registers,clock,pll8):
  self.registers=registers;self.clock=clock;self.pll8=pll8;self.pxo_available=True
  for off in (0x2908,0x290c):registers.setdefault(off,0)
  self.deadline=clock();self.running=False;self.record=dict(scope=__doc__,running=False,rate_numerator=0,rate_denominator=1)
 def owns(self,off):return off in (0x2908,0x290c)
 def settle(self):
  ns=self.registers[0x290c];num,den=self.decode(ns,self.registers[0x2908]);requested=ns&0xa00==0xa00 and not ns&0x80
  self.running=bool(requested and num and self.clock()>=self.deadline)
  self.record.update(running=self.running,rate_numerator=num,rate_denominator=den,nominal_hz=num//den)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  if not self.owns(off) or type(value) is not int or value<0 or value&~(0x00ff00ff if off==0x2908 else 0x00ff0bff):raise RuntimeError('Unsupported USB HS1 clock field')
  old=self.registers[0x290c];md=self.registers[0x2908];ns=value if off==0x290c else old
  if old&0xa00==0xa00 and (off==0x2908 and value!=md or off==0x290c and (old^value)&0x00ff01ff):raise RuntimeError('USB HS1 source/MND changes while active')
  self.decode(ns,value if off==0x2908 else md);self.settle();self.registers[off]=value
  if off==0x290c and (old^value)&0xa80:self.deadline=self.clock()+1000
 def halt_bits_clear(self):self.settle();return 1 if self.running else 0
