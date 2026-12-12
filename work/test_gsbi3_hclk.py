import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from donor_gcc_config import GccConfig
class Sensor:
 def __init__(self,c):self.clock=c.now
c=InstructionClock();m=GccConfig(Sensor(c));g=m.gsbi3_hclk
assert m.read(0x2fcc)==0xffffffff
m.write(0x2a00,0x50);assert m.read(0x2a00)==0x50 and m.read(0x2fcc)==0xffffffff
c.advance_wait(999);assert m.read(0x2fcc)==0xffffffff;c.advance_wait(1);assert m.read(0x2fcc)==0xfffffff7
m.write(0x2a00,0x10);assert m.read(0x2fcc)==0xfffffff7
m.write(0x2a00,0);c.advance_wait(1000);assert m.read(0x2fcc)==0xffffffff
g.parent_available=False;m.write(0x2a00,0x10);c.advance_wait(1000);assert m.read(0x2fcc)==0xffffffff
before=dict(m.values)
for off,value in ((0x2a00,0x11),(0x2fcc,0)):
 try:m.write(off,value)
 except RuntimeError:pass
 else:raise AssertionError('Unknown GSBI3 field/status write accepted')
 assert m.values==before
Path('outputs/verification/gsbi3-hclk-20261207.json').write_text(json.dumps(dict(passed=True,timed_gate=True,parent_loss_blocks=True,hwcg_preserves_gate=True,status_and_unknown_writes_rejected=True),indent=2))
print('PASS: integrated GCC GSBI3 gate timing/HWCG, disable, unavailable parent, and unsupported-field/status rejection')
