import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_vpe_clock import VpeClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();m=MmccConfig(c.now);p=Pll();v=m.vpe_clock=VpeClock(m.registers,c.now,m.pll_model,p)
m.access(0x118,4,True,0xf000);m.access(0x110,4,True,0xff0005);c.advance_wait(999);assert m.access(0x1c8,4)&(1<<28)
c.advance_wait(1);assert not m.access(0x1c8,4)&(1<<28) and v.record['nominal_hz']==1687500
try:m.access(0x118,4,True,2)
except RuntimeError:pass
else:raise AssertionError('Active divider accepted')
m.access(0x110,4,True,0xff0000);m.access(0x118,4,True,0x4002);m.access(0x110,4,True,0x80ff0005);c.advance_wait(1000)
assert not m.access(0x1c8,4)&(1<<28) and v.record['nominal_hz']==76800000
p.ready=False;assert m.access(0x1c8,4)&(1<<28)
try:m.access(0x110,4,True,0x10)
except RuntimeError:pass
else:raise AssertionError('Unknown CC field accepted')
Path('outputs/verification/vpe-clock-3750m-tests.json').write_text(json.dumps(dict(passed=True,pxo_div16_hz=1687500,pll8_div5_hz=76800000,gate_latency_ns=1000,pll_loss=True,active_reprogram_rejected=True,invalid_fields_rejected=True),indent=2));print('PASS: VPE integer clock timing/rates, parent loss, active/unknown field guards')

