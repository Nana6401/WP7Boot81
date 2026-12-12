import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_qup_controller import QupController
class Bus:
 running=True
 def settle(self):pass
class Apps:
 running={0x2acc:True}
 def settle(self):pass
c=InstructionClock();bus=Bus();apps=Apps();m=QupController(9,c.now,bus,apps)
m.write(None,0xc,4,1,None);c.advance_wait(1999);assert m.read(None,4,4,None)==0
c.advance_wait(1);assert m.read(None,4,4,None)==4
m.write(None,4,4,1,None);assert not m.read(None,4,4,None)&4;c.advance_wait(1000);assert m.read(None,4,4,None)==5
m.write(None,4,4,3,None);c.advance_wait(1000);assert m.read(None,4,4,None)==7
apps.running[0x2acc]=False;assert not m.read(None,4,4,None)&4
for f in (lambda:m.write(None,0x110,4,1,None),lambda:m.read(None,0x18,4,None)):
 try:f()
 except RuntimeError:pass
 else:raise AssertionError('Transfer/unknown status accepted')
Path('outputs/verification/qup-controller-4250m-tests.json').write_text(json.dumps(dict(passed=True,reset_delay_ns=2000,state_transition_ns=1000,clock_dependency=True,no_transfer_or_peer_reply=True),indent=2));print('PASS: timed QUP reset/state transitions and clock loss; transfer/status rejection')
