import sys,copy,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from instruction_clock import InstructionClock
from gicv2_model import GicV2
from qcom_rpm_model import RpmModel,IPC_BASE
from qcom_outbound_ipc import OutboundIpc
c=InstructionClock();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('13607047'));m=RpmModel(GicV2(1));m.outbound_ipc=OutboundIpc(c.now);u.mmio_map(IPC_BASE,4096,m.ipc_read,None,m.ipc_write,None)
before=copy.deepcopy((m.ctrl,m.ack,m.backend.votes,m.gic.pending,m.record['transactions']))
for bit in m.outbound_ipc.routes:
 u.reg_write(UC_ARM_REG_R2,IPC_BASE+8);u.reg_write(UC_ARM_REG_R3,1<<bit);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2)
assert m.outbound_ipc.pending==m.outbound_ipc.mask and m.outbound_ipc.record['posts']==6
assert before==(m.ctrl,m.ack,m.backend.votes,m.gic.pending,m.record['transactions'])
for value in (0,1,1<<31):
 try:m.outbound_ipc.post(value)
 except RuntimeError:pass
 else:raise AssertionError('Unknown notification accepted')
try:m.ipc_read(u,8,4,None)
except RuntimeError:pass
else:raise AssertionError('Readable acknowledgement fabricated')
Path('outputs/verification/outbound-ipc-4250m-tests.json').write_text(json.dumps(dict(passed=True,native_posting=True,pending_without_peer=True,no_irq_ack_or_vote_changes=True,unknown_bits_rejected=True,doorbell_read_rejected=True),indent=2));print('PASS: native outbound SMD/SMSM posts stay pending without peer; no IRQ/ack/vote effects')
