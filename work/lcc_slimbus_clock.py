"""SLIMbus8-bit M/N root and audio/SPS gates from clock-8960.c.

NScc/MDd0; root9, audio10, SPS12, MND8, reset7. ENABLE statusd4 bits0/1.
PXO27MHz and the existing timed audio PLL are virtual inputs. Gate latency1us
is an assumption; no SLIMbus controller, codec, packets or audio is modeled.
"""
class SlimbusClock:
 def __init__(self,registers,clock,audio):
  self.registers=registers;self.clock=clock;self.audio=audio;self.pxo_available=True
  self.deadlines={'audio':clock(),'sps':clock()};self.requested={'audio':False,'sps':False}
  self.record=dict(scope=__doc__,running={'audio':False,'sps':False},events=[],gate_latency_ns=1000)
 def owns(self,off):return off in (0xcc,0xd0,0xd4)
 def rate(self,ns):
  source=ns&7
  if source not in (0,2,6):raise RuntimeError('Unsupported SLIMbus clock source')
  hz=27000000 if source==0 and self.pxo_available else self.audio.hz() if source==2 else 0
  if ns&0x80:return 0
  divider=((ns>>3)&3)+1;m=n=1
  if ns&0x100:
   md=self.registers[0xd0];m=(md>>8)&255;n=((~(ns>>24))&255)+m
   if ns&0x60!=0x40 or not 0<m<=n<=255 or ((~md)&255)!=n:raise RuntimeError('Invalid SLIMbus M/N parameters or mode')
  return hz*m//(divider*n)
 def write(self,off,value):
  if type(value) is not int or value<0 or value>0xffffffff or off not in (0xcc,0xd0):raise RuntimeError('Invalid SLIMbus configuration/status write')
  old=self.registers[0xcc]
  if off==0xd0:
   if value&~0xffff or old&0x1600:raise RuntimeError('SLIMbus MD programming requires disabled gates/root')
  else:
   if value&~0xff0017ff:raise RuntimeError('Unknown SLIMbus NS field')
   if old&0x1600 and (old^value)&0xff0001ff:raise RuntimeError('SLIMbus parameters change while active')
   if value&0x1600:self.rate(value)
  self.registers[off]=value
  ns=self.registers[0xcc];requests={'audio':ns&0x600==0x600,'sps':bool(ns&0x1000)}
  for key,want in requests.items():
   if want!=self.requested[key]:self.requested[key]=want;self.deadlines[key]=self.clock()+1000
  self.record['events'].append(dict(offset=hex(off),value=hex(value),at_ns=self.clock()))
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):
  ns=self.registers[0xcc];hz=self.rate(ns) if ns&0x200 else 0
  audio=self.requested['audio'] and hz>0 and self.clock()>=self.deadlines['audio']
  sps=self.requested['sps'] and audio and self.clock()>=self.deadlines['sps']
  self.record.update(nominal_root_hz=hz,running={'audio':audio,'sps':sps})
  return int(audio)|(int(sps)<<1)
 def read(self,off):
  if off==0xd4:return self.status()
  if off in self.registers:return self.registers[off]
  raise RuntimeError('Unknown SLIMbus clock read')
