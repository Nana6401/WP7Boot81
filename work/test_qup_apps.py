import sys,pickle,json
from pathlib import Path
from types import SimpleNamespace
sys.path[:0]=['work','work/analysis-deps']
from gcc_qup_apps import QupApps
from gcc_gsbi3_hclk import GsbiHclkBank
from donor_gcc_config import GccConfig
from instruction_clock import InstructionClock
class Pll:
 ready=True
 def status(self):return 0x10000 if self.ready else 0
c=InstructionClock();parent=Pll();regs={};q=QupApps(regs,c.now,parent)
ns=0x2a2c;md=ns-4;q.write(md,0x100fb);q.write(ns,0xfc0b5b)
c.advance_wait(999);assert not q.halt_bits_clear(0x2fd0)
c.advance_wait(1);assert q.halt_bits_clear(0x2fd0)==1<<24 and q.rates[ns]['numerator']//q.rates[ns]['denominator']==24000000
parent.ready=False;assert not q.halt_bits_clear(0x2fd0)
parent.ready=True;assert q.halt_bits_clear(0x2fd0)==1<<24
for off,value in ((md,0x200fb),(ns,0xfc0b53),(ns,0x400),(ns,7)):
 try:q.write(off,value)
 except RuntimeError:pass
 else:raise AssertionError((off,value))
bus=GsbiHclkBank(regs,c.now);bus.write(0x2a20,0x10);c.advance_wait(1000)
g=SimpleNamespace(qup_apps=q,gsbi_hclks=bus);assert GccConfig.read(g,0x2fd0)==0xffffffff&~((1<<24)|(1<<27))
clone=pickle.loads(pickle.dumps(q));assert clone.rates==q.rates
q.write(ns,0xfc0b5b&~0x200);c.advance_wait(1000);assert not q.halt_bits_clear(0x2fd0)
Path('outputs/verification/qup-apps-3750m-tests.json').write_text(json.dumps(dict(passed=True,rate_hz=24000000,gate_latency_ns=1000,parent_loss=True,shared_halt_bits_preserved=True,active_reprogram_rejected=True,persistence=True),indent=2));print('PASS: GSBI QUP fractional rate, timed gates, PLL loss, shared halt merge, persistence and active/field guards')
# Donor's redundant16-bit one's-complement padding must preserve8-bit rates.
c2=InstructionClock();q2=QupApps({},c2.now,parent);q2.write(0x2a28,0x1fffb);q2.write(0x2a2c,0xfffc0b5b);c2.advance_wait(1000)
assert q2.read(0x2a28)==0x100fb and q2.read(0x2a2c)==0xfc0b5b and q2.rates[0x2a2c]['numerator']//q2.rates[0x2a2c]['denominator']==24000000
for off,value in ((0x2a28,0x112fb),(0x2a2c,0x12fc005b)):
 try:q2.write(off,value)
 except RuntimeError:pass
 else:raise AssertionError('Arbitrary extension pattern accepted')
print('PASS: constrained complement padding normalization keeps effective M/N and24MHz rate; unknown padding rejected')
