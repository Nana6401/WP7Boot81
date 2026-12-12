import sys
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_vpe_power import VpePower
from mmcc_vfe_power import VfePower
from mmcc_ijpeg_power import IjpegPower
c=InstructionClock();m=MmccConfig(c.now)
for attr,short,cls in [('vpe_power','vpe',VpePower),('vfe_power','vfe',VfePower),('ijpeg_power','jpeg',IjpegPower)]:
 obj=cls(m.registers,c.now);setattr(m,attr,obj);setattr(m.power_model,short,obj)
for off in (0x19c,0x198,0x1a0):m.access(off,4,True,0x11f)
assert m.access(0x1a4,4)&0x141==0
c.advance_wait(2000);assert m.access(0x1a4,4)&0x141==0x141
m.access(0x19c,4,True,0x1f);assert m.access(0x1a4,4)&0x141==0x101
m.vfe_power.rail_available=False;assert m.access(0x1a4,4)&0x141==0x100
m.access(0x1a0,4,True,0x1f);assert m.access(0x1a4,4)&0x141==0
print('PASS: independent VFE/VPE/IJPEG status bits and timed power/rail loss')
