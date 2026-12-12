"""Bounded SDCC DML registers from mmci_qcom_dml.c; DMA start is explicit.

No descriptor execution or fabricated idle/completion for an active transfer.
Reset establishes idle producer/consumer state; direct/infinite modes stop.
"""
class Dml:
 def __init__(self):
  self.regs={o:0 for o in (0,0x14,0x18,0x1c,0x24,0x28,0x2c)};self.producer_active=False;self.consumer_active=False;self.backend=None
  self.record=dict(scope=__doc__,registers=self.regs,resets=0)
 def access(self,o,write=False,value=0):
  if write:
   if o==8:
    if value!=1:raise RuntimeError('Unsupported DML reset value')
    if self.backend is not None:self.backend.cancel()
    elif self.producer_active or self.consumer_active:raise RuntimeError('Active DML reset requires DMA cancellation backend')
    for key in self.regs:self.regs[key]=0
    self.record['resets']+=1;return 0
   if o in (12,16):
    if self.backend is None:raise RuntimeError('DML start requires a descriptor/data backend')
    self.backend.start(o==12,value);return 0
   # Transaction size is written as blocks * block size by Linux's DML driver.
   # Treat it as a 32-bit latch with a separate 1MiB simulation bound;
   # retain the narrower logical-pipe and block-size register constraints.
   masks={0:0x1003f,0x14:0x1ffff,0x18:0x1ffff,0x1c:0x1f001f,0x24:0xffff,0x28:0xffffffff,0x2c:0}
   if o not in masks or value&~masks[o]:raise RuntimeError('Unsupported DML configuration '+hex(o)+' value '+hex(value))
   if o in (0x14,0x18,0x24,0x28) and (value>(1048576 if o==0x28 else 65536) or value&3):raise RuntimeError('Invalid bounded DML transfer size')
   if self.producer_active or self.consumer_active:raise RuntimeError('DML reprogramming while active')
   self.regs[o]=value;return value
  if o in self.regs:return self.regs[o]
  if o==4:return (0 if self.producer_active else 1)|(0 if self.consumer_active else 1<<16)
  if o==8:return 0
  raise RuntimeError('Unsupported DML read '+hex(o))
