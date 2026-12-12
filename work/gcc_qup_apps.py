"""GSBI1..12 QUP 8-bit M/N clocks, from clock-8960.c CLK_GSBI_QUP.
NS29cc+20*(n-1),MD=NS-4; root11/branch9/MND8/reset7, divider4:3.
PXO27MHz, voted PLL8 source3, ground5.1us virtual gate delay. Shared CFPB
halt fields are merged without changing UART/HCLK or other clock bits.
No QUP/I2C/SPI controller transactions or peripheral completions supplied.
"""
from gcc_sdc_apps import SdcApps
class QupApps(SdcApps):
 profiles={1:(0x2fcc,9),2:(0x2fcc,4),3:(0x2fcc,0),4:(0x2fd0,24),5:(0x2fd0,20),6:(0x2fd0,16),7:(0x2fd0,12),8:(0x2fd0,8),9:(0x2fd0,4),10:(0x2fd0,0),11:(0x2fd4,15),12:(0x2fd4,11)}
 def __init__(self,registers,clock,pll8):
  self.registers=registers;self.clock=clock;self.pll8=pll8;self.pxo_available=True
  self.ns={0x29cc+0x20*(n-1):n for n in self.profiles};self.md={o-4:o for o in self.ns};self.deadlines={o:0 for o in self.ns};self.running={o:False for o in self.ns};self.rates={}
  for off in (*self.ns,*self.md):registers.setdefault(off,0)
  self.record=dict(scope=__doc__,running=self.running,rates=self.rates,deadlines=self.deadlines)
 def owns(self,off):return off in self.ns or off in self.md
 def settle(self):
  for off in self.ns:
   ns=self.registers[off];num,den=self.decode(ns,self.registers[off-4]);self.running[off]=bool(ns&0xa00==0xa00 and not ns&0x80 and num and self.clock()>=self.deadlines[off]);self.rates[off]=dict(numerator=num,denominator=den)
 def read(self,off):self.settle();return self.registers[off]
 def write(self,off,value):
  if not self.owns(off) or type(value) is not int or not 0<=value<=0xffffffff:raise RuntimeError('Unsupported GSBI QUP clock field')
  raw=value
  # Donor policy emits16-bit one's-complement N fields for an8-bit QUP.
  # Accept only zero/all-one padding; model readback and rates use8-bit fields.
  if off in self.md:
   if value&0xff000000 or (value>>8)&255 not in (0,255):raise RuntimeError('Unsupported QUP MD extension')
   value&=0x00ff00ff
  else:
   if value>>24 not in (0,255):raise RuntimeError('Unsupported QUP NS extension')
   value&=0x00ffffff
  if value&~(0x00ff00ff if off in self.md else 0x00ff0bff):raise RuntimeError('Unsupported GSBI QUP clock field')
  ns_off=self.md.get(off,off);old=self.registers[ns_off];md=self.registers[ns_off-4];ns=value if off in self.ns else old
  if old&0xa00==0xa00 and (off in self.md and value!=md or off in self.ns and (old^value)&0x00ff01ff):raise RuntimeError('GSBI QUP source/MND changes while active')
  self.decode(ns,value if off in self.md else md);self.settle();self.registers[off]=value
  if raw!=value:
   rows=self.record.setdefault('complement_write_normalizations',[]);rows.append(dict(offset=off,raw=raw,effective=value));del rows[:-64]
  if off in self.ns and (old^value)&0xa80:self.deadlines[off]=self.clock()+1000
 def halt_bits_clear(self,status):
  self.settle();return sum(1<<self.profiles[n][1] for off,n in self.ns.items() if self.profiles[n][0]==status and self.running[off])
