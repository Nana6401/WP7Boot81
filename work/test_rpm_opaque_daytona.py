"""Opaque vote acceptance and transactional failure checks using real transport."""
import sys,copy
sys.path.insert(0,'work/analysis-deps')
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from qcom_rpm_model import RpmModel,ACK_IRQ,RESOURCES
from gicv2_model import GicV2
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
def stage(m,selector,value,context):
 m.write(u,0x400,4,3,None)
 m.write(u,0x600+4*RESOURCES[selector][0],4,value,None)
 m.write(u,0x42c,4,1<<selector,None)
 m.write(u,0x40c,4,context,None)
def state(m):return copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.sequence,m.gic.pending,m.gic.levels,m.record['transactions']))
def submit(m):m.ipc_write(u,8,4,4,None)
for context in (1,2):
 for value in (0xffffffff,0,123456):
  m=RpmModel(GicV2(1));stage(m,11,value,context);submit(m)
  assert m.ack[30]==value and m.backend.votes[str(context)]['daytona_fabric']==value and m.gic.levels[ACK_IRQ]
for selector,value in ((11,4000001),(11,0xfffffffe),(8,0xffffffff),(5,0xffffffff),(3,0xffffffff)):
 m=RpmModel(GicV2(1));stage(m,selector,value,1);before=state(m)
 try:submit(m)
 except RuntimeError:pass
 else:raise AssertionError((selector,value))
 assert before==state(m)
m=RpmModel(GicV2(1));stage(m,11,0xffffffff,1)
m.write(u,0x600+25*4,4,2,None);m.write(u,0x42c,4,(1<<11)|(1<<5),None);before=state(m)
try:submit(m)
except RuntimeError:pass
else:raise AssertionError('Mixed invalid transaction accepted')
assert before==state(m)
print('PASS: bounded opaque daytona votes, both contexts, IRQ, range guards and atomic rejection')
