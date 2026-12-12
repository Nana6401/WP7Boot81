import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_rot_power import RotPower
from mmcc_vcodec_power import VcodecPower
c=InstructionClock();m=MmccConfig(c.now);m.extra_power={'rot':RotPower(m.registers,c.now),'vdc':VcodecPower(m.registers,c.now)};m.power_model.extra={7:m.extra_power['rot'],3:m.extra_power['vdc']}
m.access(0x18c,4,True,0x11f);c.advance_wait(1999);assert m.access(0x1a4,4)&0x88==0
c.advance_wait(1);assert m.access(0x1a4,4)&0x88==0x80
m.access(0x194,4,True,0x10f);c.advance_wait(2000);assert m.access(0x1a4,4)&0x88==0x88
m.access(0x18c,4,True,0x1f);assert m.access(0x1a4,4)&0x88==8
m.extra_power['vdc'].rail_available=False;assert m.access(0x1a4,4)&0x88==0
try:m.access(0x194,4,True,0x400)
except RuntimeError:pass
else:raise AssertionError('Unknown power field')
Path('outputs/verification/rot-vdc-power-4b-tests.json').write_text(json.dumps(dict(passed=True,rot_status_bit=7,vdc_status_bit=3,ramp_ns=2000,independent_status=True,rail_loss=True,invalid_fields_rejected=True),indent=2));print('PASS: independent timed ROT/VDC power, rail loss and invalid field guards')
