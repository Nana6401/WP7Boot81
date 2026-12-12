import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_ijpeg_power import IjpegPower
from mmcc_mdp_power import MdpPower
c=InstructionClock();m=MmccConfig(c.now);m.ijpeg_power=IjpegPower(m.registers,c.now);m.power_model.jpeg=m.ijpeg_power
m.access(0x1a0,4,True,0x1f);m.access(0x1a0,4,True,0x11f);c.advance_wait(1999);assert not m.access(0x1a4,4)&0x100
c.advance_wait(1);assert m.access(0x1a4,4)&0x100 and not m.access(0x1a4,4)&0x10
mdp=MdpPower(m.registers,c.now);m.power_model.mdp=mdp;m.registers[0x190]=0x11f;mdp.request(0x11f);c.advance_wait(2000);assert m.access(0x1a4,4)&0x110==0x110
m.access(0x1a0,4,True,0x1f);assert m.access(0x1a4,4)&0x110==0x10
try:m.access(0x1a0,4,True,0x400)
except RuntimeError:pass
else:raise AssertionError('Unknown power field accepted')
m.access(0x1a0,4,True,0x31f);c.advance_wait(2000);assert m.access(0x1a4,4)&0x100;m.ijpeg_power.rail_available=False;assert not m.access(0x1a4,4)&0x100
Path('outputs/verification/ijpeg-power-3750m-tests.json').write_text(json.dumps(dict(passed=True,ramp_ns=2000,no_early_status=True,shared_mdp_status_preserved=True,rail_loss=True,invalid_fields_rejected=True),indent=2));print('PASS: IJPEG timed switch, no early powered status, independent MDP bit, rail loss and field guards')
