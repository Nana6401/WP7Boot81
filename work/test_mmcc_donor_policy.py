import sys,copy
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig,MASKS
from instruction_clock import InstructionClock
clock=InstructionClock(1000000000);m=MmccConfig(clock.now)
assert MASKS[8]==0x7c000000
m.access(8,4,True,0x44001000);clock.advance_instructions(1000);assert m.access(0x1dc,4)==0xffffdfff
gate=m.clock_model
before=(gate.running,gate.requested,gate.pending,gate.deadline,copy.deepcopy(gate.record))
for value in [0x54001000,0x74001000,0x7c001000,0x44001000]:
 m.access(8,4,True,value);assert m.access(8,4)==value
 assert before==(gate.running,gate.requested,gate.pending,gate.deadline,copy.deepcopy(gate.record))
 assert m.access(0x1dc,4)==0xffffdfff
try:m.access(8,4,True,0xc4001000);raise AssertionError('Accepted unreviewed policy bit')
except RuntimeError:pass
print('PASS: provisional donor bit28 latch has no modeled clock/status/engine effect; other unreviewed bits rejected')
