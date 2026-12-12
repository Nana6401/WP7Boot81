"""Banked MDP M/N clock; gate status only, no GPU/command/DMA engine.

clock-8960.c: CC0xc0, MD0/1 0xc4/c8, NS0xd0, haltC0x1d0 bit10.
Sources:0 PXO,1 PLL2,2 PLL8,4 ground.8-bit M/N with dual-edge mode2.
Virtual gate latency1us; source power/lock availability is derived.
"""
class MdpMndClock:
 control_offset=0xc0
 status_offset=0x1d0
 enable_mask=0xfe5
 def __init__(self,registers,clock,pll_bank,pll8=None,parent_available=True):
  self.registers=registers;self.clock=clock;self.pll_bank=pll_bank;self.pll8=pll8;self.requested=False;self.running=False;self.pending=False;self.deadline=clock();self.signature=None
  self.parent_available=parent_available
  self.record=dict(scope=__doc__,requested=False,running=False,transition_ns=1000,events=[])
 def source_hz(self,source):
  if source==0:return 27000000 if self.parent_available else 0
  if source==1:
   pll=getattr(self.pll_bank,'pll2_backend',None);return pll.hz() if pll is not None else 0
  if source==2:return 384000000 if self.pll8 is not None and self.pll8.status() else 0
  if source==4:return 0
  raise RuntimeError('Unsupported MDP clock source '+str(source))
 def decode(self,cc):
  bank=(cc>>11)&1;ns=self.registers[0xd0];md=self.registers[0xc4+4*bank]
  if ns&(1<<(31-bank)):raise RuntimeError('MDP active bank is held in M/N reset')
  source=(ns>>(0 if bank else 3))&7;hz=self.source_hz(source)
  mnd=bool(cc&(1<<(5 if bank else 8)));mode=(cc>>(6 if bank else 9))&3
  m=(md>>8)&255;n=1
  if mnd:
   n=((~(ns>>(14 if bank else 22)))&255)+m
   if mode!=2 or not 0<m<n<=255 or n!=((~md)&255):raise RuntimeError('Invalid or unsupported MDP M/N configuration')
  else:m=1
  return (bank,source,m,n,hz)
 def validate_control(self,value):
  if value&5==5:self.decode(value)
 def configure(self,offset,value):
  cc=self.registers[0xc0];active=(cc>>11)&1;enabled=cc&5==5
  if offset in (0xc4,0xc8):
   if value&~0xffff or (enabled and offset==0xc4+4*active and value!=self.registers[offset]):raise RuntimeError('MDP MD programming requires an inactive bank')
  elif offset==0xd0:
   active_mask=(0xff<< (14 if active else 22))|(7<<(0 if active else 3))|(1<<(31-active))
   if value&~0xffffc03f or (enabled and (value^self.registers[offset])&active_mask):raise RuntimeError('MDP NS programming alters an active bank or unsupported fields')
  else:raise RuntimeError('Unknown MDP configuration register')
 def request(self,value):
  self.validate_control(value);requested=value&5==5
  sig=self.decode(value) if requested else None
  if requested!=self.requested or sig!=self.signature:
   self.requested=requested;self.signature=sig;self.deadline=self.clock()+1000;self.pending=True;self.running=False
   self.record['events'].append(dict(operation='gate_or_bank',virtual_ns=self.clock(),requested=requested,signature=sig,deadline=self.deadline))
  self.record['requested']=self.requested
 def settle(self):
  sig=self.decode(self.registers[0xc0]) if self.requested else None
  ready=bool(sig and sig[4])
  self.running=self.requested and ready and self.clock()>=self.deadline
  self.pending=self.clock()<self.deadline
  self.record['running']=self.running
  if sig:self.record.update(active_bank=sig[0],source=sig[1],rate_numerator=sig[4]*sig[2],rate_denominator=sig[3],nominal_hz=sig[4]*sig[2]//sig[3])
  if len(self.record['events'])>128:del self.record['events'][:-128]
 def status(self):self.settle();return 0xffffffff^((1<<10) if self.running else 0)
