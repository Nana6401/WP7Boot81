"""Guarded opaque donor daytona vote; no effective clock frequency inferred."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-rpm-opaque-daytona.json'

def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['rpm_model']
 if g['kernel_instruction_estimate']!=1434356207 or g.get('kernel_debug_events') or m.sequence!=30 or m.request[30]!=0xffffffff or m.ctrl[3:15]!=[1,0,0,0,0,0,0,0,1<<11,0,0,0] or any(m.ctrl[15:]):raise ValueError('Opaque daytona checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c55410 or u.reg_read(UC_ARM_REG_R2)!=4 or debug_read(u,0x85c55410,2)!=bytes.fromhex('9a60') or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+8,True,4).get('physical_address')!='0x2011008':raise ValueError('Unexpected RPM submission')
 def state():return (architectural_state(u),g['instruction_clock'].now(),copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.sequence,m.gic.pending,m.gic.levels,m.record['transactions'])))
 before=state()
 import qcom_rpm_model
 updated=importlib.reload(qcom_rpm_model)
 type(m.backend).prepare.__code__=updated.VirtualClockVotes.prepare.__code__
 m.profile.update(opaque_daytona_vote=0xffffffff,opaque_vote_scope='Raw donor daytona request retained; maximum-marker interpretation unconfirmed; no effective frequency or hardware side effect')
 g['out']['opaque_daytona_upgrade']=dict(fix=52,checkpoint=g['kernel_instruction_estimate'],scope=m.profile['opaque_vote_scope'],cpu_ram_clock_and_protocol_state_unchanged=True)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
