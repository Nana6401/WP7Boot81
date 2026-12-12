"""Disabled SR PLL1/PLL3 parameter model, using clock-8960.c offsets.

No external votes or direct activation are supported. FSM arming alone does
not lock a PLL. Initial zero state is a virtual scenario, not a measurement.
"""
ROOTS=(0x31c,0x338)
class MmccDisabledPll:
 def __init__(self):
  self.values={b+o:0 for b in ROOTS for o in (0,4,8,12,16,20)}
  self.record=dict(scope=__doc__,reads=[],writes=[],errors=[])
 def owns(self,off):return off in self.values or off in (0x334,0x350)
 def access(self,off,write=False,value=0):
  pll2=getattr(self,'pll2_backend',None)
  if pll2 is not None and 0x31c<=off<=0x334:return pll2.access(off,write,value)
  base=next((b for b in ROOTS if 0<=off-b<=24 and (off-b)%4==0),None)
  masks={0:0x001fff30,4:0x313ff,8:0x7ffff,12:0x7ffff,16:0x0ffe0000}
  if base is None or (write and (off-base not in masks or not 0<=value<=0xffffffff or value&~masks[off-base])):
   self.record['errors'].append(dict(offset=hex(off),write=write,value=value));raise RuntimeError('Unsupported MMCC PLL activation or bits at '+hex(off))
  if self.values[base]&7:raise RuntimeError('Active MMCC PLL requires transition backend')
  if write:self.values[off]=value
  result=0 if off==base+24 else self.values[off]
  events=self.record['writes' if write else 'reads'];events.append(dict(offset=hex(off),value=result))
  if len(events)>128:del events[:-128]
  return result
