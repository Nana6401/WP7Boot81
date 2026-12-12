import sys
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig
c=InstructionClock();m=MmccConfig(c.now)
m.access(8,4,True,0x40001400);c.advance_instructions(1000)
assert m.access(0x1dc,4)==0xffffd7ff
m.access(8,4,True,0x40001000);c.advance_instructions(1000)
assert m.access(0x1dc,4)==0xffffdfff and m.clock_model.running and not m.mdp_ahb_clock.running
m.access(0xc0,4,True,0xff0005);m.access(0x16c,4,True,0xff0001);c.advance_instructions(1000)
assert m.access(0x1e8,4)==0xffffdfff
m.access(0xc0,4,True,0xff0004);assert m.access(0x1e8,4)==0xffffffff
m.access(0xc0,4,True,0xff0005);c.advance_instructions(1000);assert m.access(0x1e8,4)==0xffffdfff
m.registers[0xd0]=0x18
try:m.access(0x1d0,4);raise AssertionError('Unmodeled MDP source reported running')
except RuntimeError:pass
m.registers[0xd0]=0;m.registers[0x5c]=1<<13
try:m.access(0x1cc,4);raise AssertionError('Unmodeled VSYNC source reported running')
except RuntimeError:pass
print('PASS: independent ROT/MDP shared halt bits, LUT follows parent loss/recovery, unsupported source selections never report ready')
