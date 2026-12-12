import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from gcc_l2_hfpll import L2Hfpll
c=InstructionClock();r={0x3404:0x400000};p=L2Hfpll(r,c.now)
def reject(off,value):
 try:p.write(off,value)
 except RuntimeError:return
 raise AssertionError('Invalid transition accepted')
p.write(0x3408,24);p.write(0x3400,2);c.advance_wait(4999);reject(0x3400,6);c.advance_wait(1);p.write(0x3400,6);c.advance_wait(59999);reject(0x3400,7);c.advance_wait(1);p.write(0x3400,7);assert p.record['locked'] and p.record['output_hz']==648000000
reject(0x3408,25);p.parent_available=False;p.read(0x3400);assert not p.record['locked'] and p.record['output_hz']==0
p.write(0x3400,0);p.write(0x3408,0);p.write(0x3400,2);c.advance_wait(5000);reject(0x3400,6);reject(0x3418,1)
Path('outputs/verification/l2-hfpll-4b-tests.json').write_text(json.dumps(dict(passed=True,bypass_delay_ns=5000,lock_delay_ns=60000,integer_output_hz=648000000,early_enable_rejected=True,invalid_parameters_rejected=True,parent_loss_removes_output=True,active_reprogram_rejected=True),indent=2));print('PASS: L2 HFPLL timing/derived output and negative controls')

p=L2Hfpll({0x3404:0x400000},c.now);p.write(0x3408,44);p.write(0x3414,0x100c000);p.write(0x3400,2);c.advance_wait(5000);p.write(0x3400,6);c.advance_wait(60000);p.write(0x3400,7);assert p.record['output_hz']==1188000000
print('PASS: exact donor integer L44/M0/N0 and DROOP100c000 profile')

assert p.read(0x3420)==0x1000;p.parent_available=False;assert p.read(0x3420)==0
try:p.write(0x3420,0x1000)
except RuntimeError:pass
else:raise AssertionError('Writable lock status')
print('PASS: donor statusbit12 derives from timed lock, source loss and read-only guard')
