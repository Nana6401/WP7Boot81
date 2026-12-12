"""Bounded donor control bit1 latch; physical meaning remains unconfirmed."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R2,UC_ARM_REG_R3
PLAN=Path(__file__).resolve().parent/'live-rpm-control-bit1.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['rpm_model']
 if g['kernel_instruction_estimate']!=1389484151 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unsupported virtual RPM control bits' or m.profile['rpm_control_mask']!=0x14 or len(m.record['transactions'])!=12 or m.request[18]!=0x16 or m.ctrl[3:15]!=[1,0,0,0,0,0,0,0,8,0,0,0] or any(m.ctrl[15:]):raise ValueError('RPM bit1 checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c55410 or u.reg_read(UC_ARM_REG_R2)!=4 or debug_read(u,0x85c55410,2)!=bytes.fromhex('9a60') or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+8,True,4).get('physical_address')!='0x2011008':raise ValueError('Unexpected native RPM submission')
 before=(architectural_state(u),g['instruction_clock'].now(),copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.sequence,m.gic.pending,m.gic.levels,m.record['transactions'])))
 import qcom_rpm_model
 updated=importlib.reload(qcom_rpm_model)
 type(m.backend).prepare.__code__=updated.VirtualClockVotes.prepare.__code__
 m.profile['rpm_control_mask']=0x16
 scope='Explicit donor control bit1 latch, physical identity unconfirmed; no physical power, clock, sleep or regulator effect; normal validated transport and IRQ acknowledgement retained'
 g['out']['rpm_bit1_upgrade']=dict(fix=29,checkpoint=g['kernel_instruction_estimate'],scope=scope,cpu_ram_clock_and_existing_protocol_state_unchanged=True)
 m.record['control_bit1_scope']=scope
 assert before==(architectural_state(u),g['instruction_clock'].now(),copy.deepcopy((m.ctrl,m.request,m.ack,m.backend.votes,m.sequence,m.gic.pending,m.gic.levels,m.record['transactions'])))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
