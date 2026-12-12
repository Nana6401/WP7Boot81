"""Timed host CMD0 transmission and SDCC1 interrupt136; no card reply/data."""
import json,importlib,copy
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3,UC_ARM_REG_R2
PLAN=Path(__file__).resolve().parent/'live-sdcc-cmd0.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['sdcc_idle'];ic=g['gic_model']
 if g['kernel_instruction_estimate']!=1456249201 or g.get('kernel_debug_events') or hasattr(m,'pending_command') or m.regs[12]!=0:raise ValueError('CMD0 checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x856cc260 or u.reg_read(UC_ARM_REG_R2)!=0x400 or describe_mapping(u,u.reg_read(UC_ARM_REG_R3)+12,True,4).get('physical_address')!='0x1240000c':raise ValueError('Unexpected CMD0 store')
 if not ic.enabled[4]&0x100 or ic.edge_triggered(136) or (ic.words.get(0x888,0)&255)!=1:raise ValueError('Guest SDCC IRQ routing differs from documented136 level')
 def state():return (architectural_state(u),g['instruction_clock'].now(),dict(m.regs),copy.deepcopy((ic.pending,ic.active,ic.levels)))
 before=state()
 import qcom_sdcc_idle,native_block_observer,arm_wfi_wait
 cls=importlib.reload(qcom_sdcc_idle).SdccIdle
 for name in ('read','write','reset'):getattr(type(m),name).__code__=getattr(cls,name).__code__
 for name in ('poll','update_irq'):setattr(type(m),name,getattr(cls,name))
 m.gic=ic;m.pending_command=None;m.status_flags=0;m.command_events=[];m.record['command_events']=m.command_events
 observer=g['native_observer'];old_poll=type(observer).poll;new_poll=importlib.reload(native_block_observer).NativeObserver.poll
 old_poll.__code__=new_poll.__code__
 old_wait=type(g['wfi_wait']).after_slice;new_wait=importlib.reload(arm_wfi_wait).WfiWait.after_slice;old_wait.__code__=new_wait.__code__
 g['out']['sdcc_cmd0_upgrade']=dict(fix=59,checkpoint=g['kernel_instruction_estimate'],scope=__doc__,latency_ns=10000,latency_origin='Explicit virtual assumption',irq=136)
 assert before==state()
 PLAN.rename(PLAN.with_suffix('.applied.json'))
