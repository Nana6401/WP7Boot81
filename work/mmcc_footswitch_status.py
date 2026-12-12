"""Read-only stable footswitch state from existing virtual ENABLE controls.

Donor VDD predicates map VPE/GRP3D/JPEG to status bits6/5/8 at offset1a4.
Primary footswitch-8x60.c maps their controls to19c/188/1a0 and ENABLE bit8.
Initial virtual controls are disabled; absent JPEG control is explicitly OFF.
An optional timed MDP backend supplies bit4. Other domain transitions remain rejected by the enclosing MMCC model.
"""
DOMAINS={'VDD_VPE':(0x19c,6,0x263e4),'VDD_GRP3D':(0x188,5,0x26ef8),'VDD_JPEG':(0x1a0,8,0x279d8)}
class FootswitchStatus:
 offset=0x1a4
 def __init__(self,registers):
  self.registers=registers
  self.record=dict(scope=__doc__,reads=0,last_status=None,domains={n:dict(control=hex(a),status_bit=b,donor_predicate_rva=hex(r),initial_enabled=bool(registers.get(a,0)&0x100)) for n,(a,b,r) in DOMAINS.items()},power_transitions_supported=False)
 def status(self):
  jpeg=getattr(self,'jpeg',None)
  vpe=getattr(self,'vpe',None)
  gfx3d=getattr(self,'gfx3d',None)
  value=sum(1<<bit for name,(off,bit,rva) in DOMAINS.items() if (name!='VDD_GRP3D' or gfx3d is None) and (name!='VDD_VPE' or vpe is None) and (name!='VDD_JPEG' or jpeg is None) and self.registers.get(off,0)&0x100)
  if gfx3d is not None and gfx3d.status():value|=1<<5
  if vpe is not None and vpe.status():value|=1<<6
  if jpeg is not None and jpeg.status():value|=1<<8
  vfe=getattr(self,'vfe',None)
  if vfe is not None and vfe.status():value|=1
  mdp=getattr(self,'mdp',None)
  if mdp is not None and mdp.status():value|=1<<4
  for bit,power in getattr(self,'extra',{}).items():
   if power.status():value|=1<<bit
  self.record['reads']+=1;self.record['last_status']=value;return value
