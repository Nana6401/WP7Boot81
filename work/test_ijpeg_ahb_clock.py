import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_ijpeg_ahb_clock import IjpegAhbClock
c=InstructionClock();m=MmccConfig(c.now);m.aux_ahb_clocks={'ijpeg':IjpegAhbClock(c.now)}
m.access(8,4,True,0x20);c.advance_wait(999);assert m.access(0x1dc,4)&(1<<9)
c.advance_wait(1);assert not m.access(0x1dc,4)&(1<<9) and m.access(0x1dc,4)&(1<<11)
m.access(8,4,True,0x20|(1<<10));c.advance_wait(1000);assert m.access(0x1dc,4)&((1<<9)|(1<<11))==0
m.access(8,4,True,1<<10);c.advance_wait(1000);assert m.access(0x1dc,4)&(1<<9) and not m.access(0x1dc,4)&(1<<11)
try:m.access(8,4,True,1)
except RuntimeError:pass
else:raise AssertionError('Unknown MMCC gate enabled')
Path('outputs/verification/ijpeg-ahb-3750m-tests.json').write_text(json.dumps(dict(passed=True,timed_gate=True,shared_mdp_halt_bits_preserved=True,unknown_gate_rejected=True),indent=2));print('PASS: IJPEG timed AHB gate, shared MDP halt preservation, disable and unknown-gate rejection')
from mmcc_vfe_ahb_clock import VfeAhbClock
m.aux_ahb_clocks['vfe']=VfeAhbClock(c.now);m.access(8,4,True,(1<<10)|(1<<13));c.advance_wait(999);assert m.access(0x1dc,4)&(1<<14)
c.advance_wait(1);assert not m.access(0x1dc,4)&((1<<11)|(1<<14)) and m.access(0x1dc,4)&(1<<9)
print('PASS: VFE AHB timing and independent IJPEG/MDP halt bits')

from mmcc_vpe_ahb_clock import VpeAhbClock
m.aux_ahb_clocks['vpe']=VpeAhbClock(c.now);m.access(8,4,True,(1<<10)|(1<<13)|(1<<16));c.advance_wait(999);assert m.access(0x1dc,4)&(1<<15)
c.advance_wait(1);assert not m.access(0x1dc,4)&((1<<11)|(1<<14)|(1<<15)) and m.access(0x1dc,4)&(1<<9)
print('PASS: VPE AHB timing and independent VFE/IJPEG/MDP halt bits')

from mmcc_gfx3d_ahb_clock import Gfx3dAhbClock
m.aux_ahb_clocks['gfx3d']=Gfx3dAhbClock(c.now);m.access(8,4,True,(1<<3)|(1<<10)|(1<<13)|(1<<16));c.advance_wait(999);assert m.access(0x1dc,4)&(1<<4)
c.advance_wait(1);assert not m.access(0x1dc,4)&((1<<4)|(1<<11)|(1<<14)|(1<<15))
m.aux_ahb_clocks['gfx3d'].parent_available=False;assert m.access(0x1dc,4)&(1<<4)
print('PASS: GFX3D AHB timing/source loss and independent shared halt bits')

from mmcc_vcodec_ahb_clock import VcodecAhbClock
m.aux_ahb_clocks['vcodec']=VcodecAhbClock(c.now);m.access(8,4,True,(1<<3)|(1<<10)|(1<<11)|(1<<13)|(1<<16));c.advance_wait(999);assert m.access(0x1dc,4)&(1<<12)
c.advance_wait(1);assert not m.access(0x1dc,4)&((1<<11)|(1<<12)|(1<<14)|(1<<15))
print('PASS: VCODEC AHB timing and shared halt preservation')
