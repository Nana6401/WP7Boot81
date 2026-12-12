"""Stable disabled PLL8/PLL14/GPLL1 virtual inputs, not measured reset values.

Register locations follow clock-8960.c. Mode/parameters are disabled inputs;
lock cannot be true without an active PLL backend. FSM voting may be armed
with explicitly zero external votes; no vote command backend is installed. Bounded parameter latches
may be programmed while disabled; activation remains unsupported.
"""
PLLS={'PLL8':(0x3140,0x3158),'PLL14':(0x31c0,0x31d8),'GPLL1':(0x3160,0x3178)}
class DisabledPllBank:
 def __init__(self,plls=None):
  self.plls=dict(PLLS if plls is None else plls)
  self.values={base+off:0 for base,status in self.plls.values() for off in [0,4,8,12,16,20]}
  self.status_modes={status:base for base,status in self.plls.values()}
  self.record=dict(scope=__doc__,mode='All modeled PLLs explicitly disabled; no physical reset or lock measurement',reads=[],writes=[],errors=[])
  if 0x3140 in self.values:self.record['external_votes']=0
 def owns(self,off):return off in self.values or off in self.status_modes or (off==0x34c0 and 0x3140 in self.values)
 def read(self,off):
  backend=getattr(self,'vote_backend',None)
  audio=getattr(self,'audio_vote_backend',None)
  if off==0x18 and audio is not None:value=audio.status()
  elif off==0x3158 and backend is not None:value=backend.status()
  elif off==0x34c0 and backend is not None:value=backend.votes
  elif off==0x34c0 and 0x3140 in self.values:value=0 # Explicit zero external votes in this disabled scenario.
  elif off in self.status_modes:
   if self.values[self.status_modes[off]]&7:raise RuntimeError('Active PLL state requires a PLL transition backend')
   value=0
  elif off in self.values:value=self.values[off]
  else:raise RuntimeError('Unmodeled PLL register '+hex(off))
  self.record['reads'].append(dict(offset=hex(off),value=value))
  if len(self.record['reads'])>128:del self.record['reads'][:-128]
  return value
 def write(self,off,value):
  audio=getattr(self,'audio_vote_backend',None)
  if audio is not None and audio.in_use():raise RuntimeError('Cannot reprogram audio PLL with an outstanding vote or transition')
  backend=getattr(self,'vote_backend',None)
  if off==0x34c0 and backend is not None:return backend.write(value)
  if 0x3140<=off<=0x3158 and backend is not None and backend.in_use():raise RuntimeError('Cannot reprogram PLL8 with an outstanding vote or transition')
  if off==0x34c0 and 0x3140 in self.values:
   self.record['errors'].append(dict(offset=hex(off),value=value,pll8_parameters={hex(o):self.values[o] for o in (0x3140,0x3144,0x3148,0x314c,0x3154)}))
   raise RuntimeError('PLL vote requires a timed activation backend and valid firmware parameters; requested '+hex(value)+' at 0x34c0')
  base=next((b for b,s in getattr(self,'plls',PLLS).values() if off in (b,b+4,b+8,b+12,b+16,b+20)),None)
  masks={0:0x30,4:0x400004ff,8:0x7ffff,12:0x0347ffff,16:0x3000,20:0x011bd625}
  if base in (0,0x3140,0x31c0):masks.update({0:0x001fff30,4:0x313ff,12:0x7ffff,20:0x0ffe0000})
  if base is None or not isinstance(value,int) or value<0 or value>0xffffffff or self.values[base]&7 or value&~masks[off-base]:
   self.record['errors'].append(dict(offset=hex(off),value=value))
   raise RuntimeError('Unsupported PLL activation or parameter bits at '+hex(off))
  self.values[off]=value
  self.record.setdefault('writes',[]).append(dict(offset=hex(off),value=value,disabled=True))
  if len(self.record['writes'])>128:del self.record['writes'][:-128]
