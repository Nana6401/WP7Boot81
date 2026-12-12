import sys,copy,pickle,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from gicv2_model import GicV2
from qcom_rpm_model import RpmModel,IPC_BASE
from apcs_l2_aux_select import L2AuxSelect
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('0160026800bf'));m=RpmModel(GicV2(1));m.l2_aux_select=L2AuxSelect();u.mmio_map(IPC_BASE,4096,m.ipc_read,None,m.ipc_write,None)
before=copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.gic.pending,m.record['transactions']))
for val in (3,1,0):
 u.reg_write(UC_ARM_REG_R0,IPC_BASE+0x28);u.reg_write(UC_ARM_REG_R1,val);u.emu_start(0x10001,0x10004,count=2);assert u.reg_read(UC_ARM_REG_R2)==val
assert before==(m.ctrl,m.request,m.ack,m.backend.votes,m.gic.pending,m.record['transactions'])
for args in ((0x28,1,3),(0x28,4,2),(0x28,4,4),(0x24,4,3)):
 try:m.ipc_write(u,*args,None)
 except RuntimeError:pass
 else:raise AssertionError('Unknown selector/offset accepted')
assert pickle.loads(pickle.dumps(m.l2_aux_select)).value==0
Path('outputs/verification/l2-aux-select-4b-tests.json').write_text(json.dumps(dict(passed=True,native_store_load=True,rpm_ack_irq_and_vote_state_unchanged=True,invalid_values_width_offsets_rejected=True,persistence=True),indent=2));print('PASS: native L2 AUX store/load and bounded fields; RPM state/IRQ unchanged')
