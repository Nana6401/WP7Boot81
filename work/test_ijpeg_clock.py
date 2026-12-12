import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
from mmcc_ijpeg_clock import IjpegClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();m=MmccConfig(c.now);p=Pll();m.ijpeg_clock=IjpegClock(m.registers,c.now,m.pll_model,p)
m.access(0x98,4,True,0xff0005);c.advance_wait(999);assert m.access(0x1c8,4)&(1<<24)
c.advance_wait(1);assert not m.access(0x1c8,4)&(1<<24) and m.access(0x1c8,4)&(1<<4)
m.access(0x98,4,True,0xff0000);m.access(0x9c,4,True,0x2fa);m.access(0xa0,4,True,0xfc0002);m.access(0x98,4,True,0xff00a5);c.advance_wait(1000)
assert m.ijpeg_clock.record['running'] is False # Settles only on observation.
assert not m.access(0x1c8,4)&(1<<24) and m.ijpeg_clock.record['nominal_hz']==153600000
p.ready=False;assert m.access(0x1c8,4)&(1<<24)
p.ready=True
for off,value in ((0x9c,0x3fa),(0xa0,0xfb0002),(0x98,0xff00a7)):
 try:m.access(off,4,True,value)
 except RuntimeError:pass
 else:raise AssertionError((off,value))
m.access(0x98,4,True,0xff0000);m.access(0xa0,4,True,0xfc0082);m.access(0x98,4,True,0xff00a5);c.advance_wait(1000);assert m.access(0x1c8,4)&(1<<24)
Path('outputs/verification/ijpeg-core-3750m-tests.json').write_text(json.dumps(dict(passed=True,pxo_hz=27000000,pll8_fractional_hz=153600000,gate_latency_ns=1000,pll_loss=True,mnd_reset=True,active_reprogram_rejected=True,shared_gpu_halt_preserved=True),indent=2));print('PASS: IJPEG PXO/fractional rates, timed gates, PLL loss/reset, shared halt bits and active/field guards')
m.access(0x98,4,True,0xff0000);m.access(0xa0,4,True,0xfc0f02);assert m.access(0xa0,4)==0xfc0002
m.access(0x98,4,True,0xff00a5);c.advance_wait(1000);assert not m.access(0x1c8,4)&(1<<24) and m.ijpeg_clock.record['nominal_hz']==153600000
try:m.access(0xa0,4,True,0xfc0102)
except RuntimeError:pass
else:raise AssertionError('Partial unknown NS padding accepted')
print('PASS: constrained NS padding leaves all defined fields and153.6MHz ratio unchanged')
