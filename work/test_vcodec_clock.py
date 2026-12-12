import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_vcodec_clock import VcodecClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();m=MmccConfig(c.now);p=Pll();v=m.vcodec_clock=VcodecClock(m.registers,c.now,m.pll_model,p)
m.access(0xf8,4,True,0xc0ff0005);c.advance_wait(999);assert m.access(0x1d0,4)&(1<<29)
c.advance_wait(1);assert not m.access(0x1d0,4)&(1<<29) and v.record['nominal_hz']==27000000
m.access(0x128,4,True,0x1fb);m.access(0x100,4,True,(0xfc<<19)|(2<<27));m.access(0xf8,4,True,0xc0ff3405);assert m.access(0x1d0,4)&(1<<29);c.advance_wait(1000);assert not m.access(0x1d0,4)&(1<<29) and v.record['nominal_hz']==96000000
try:m.access(0x128,4,True,0x2fb)
except RuntimeError:pass
else:raise AssertionError('Active MD accepted')
p.ready=False;assert m.access(0x1d0,4)&(1<<29)
Path('outputs/verification/vcodec-clock-4b-tests.json').write_text(json.dumps(dict(passed=True,pxo_hz=27000000,bank1_fractional_hz=96000000,gate_bank_delay_ns=1000,active_reprogram_rejected=True,pll_loss=True),indent=2));print('PASS: VCODEC banked M/N rates, bank delay, parent loss and active-bank protection')
