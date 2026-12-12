import sys
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig
from instruction_clock import InstructionClock
c=InstructionClock();m=MmccConfig(c.now)
for bank in (1,0):
 ns=(bank<<30)|((3 if bank else 1)<<(26 if bank else 22))
 m.access(0xe8,4,True,ns);m.access(0xe0,4,True,0xff0005);c.advance_instructions(1000)
 assert m.access(0x1d0,4)==0xffff7fff and m.rot_core_clock.record['nominal_hz']==27000000//(4 if bank else 2)
 before=dict(m.registers)
 try:m.access(0xe8,4,True,ns^(1<<(26 if bank else 22)));raise AssertionError('Changed active ROT divider')
 except RuntimeError:pass
 assert before==m.registers
 m.access(0xe0,4,True,0xff0000)
print('PASS: both ROT divider banks, derived PXO rates and latency; active-bank programming rejected')
