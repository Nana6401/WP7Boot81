"""Bounded SDC reset latches and SDCC1 reset connection."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R6,UC_ARM_REG_R5
PLAN=Path(__file__).resolve().parent/'live-sdcc-reset.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['gcc_config_model'];d=g['sdcc_idle']
 if g['kernel_instruction_estimate']!=1455885096 or g.get('kernel_debug_events') or 0x2830 in m.values:raise ValueError('SDCC reset checkpoint mismatch')
 address=u.reg_read(UC_ARM_REG_R6)+u.reg_read(UC_ARM_REG_R5)
 if u.reg_read(UC_ARM_REG_PC)!=0x856dba46 or describe_mapping(u,address,False,4).get('physical_address')!='0x902830':raise ValueError('Unexpected SDC reset read')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values),dict(d.regs))
 import donor_gcc_config,qcom_sdcc_idle
 module=importlib.reload(donor_gcc_config);cls=module.GccConfig;new=importlib.reload(qcom_sdcc_idle).SdccIdle
 type(m).access.__globals__['MASKS']=module.MASKS
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(cls,name).__code__
 type(d).reset=new.reset;type(d).write.__code__=new.write.__code__
 for o in range(0x2830,0x28b1,0x20):m.values[o]=0;m.record['configuration_masks'][hex(o)]='0x1'
 m.sdcc_idle=d
 g['out']['sdcc_reset_upgrade']=dict(fix=56,checkpoint=g['kernel_instruction_estimate'],scope='SDC1..5 reset bit0 latches, initially deasserted virtual inputs; SDC1 assertion clears idle controller configuration, not a transfer success')
 assert before==(architectural_state(u),g['instruction_clock'].now(),{o:m.values[o] for o in before[2]},dict(d.regs))
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_globals_plan(g):
 path=PLAN.with_name('live-sdcc-reset-globals.json')
 if not path.exists():return
 u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=1455885102 or u.reg_read(UC_ARM_REG_PC)!=0x856dba54 or m.values[0x2830]!=0 or g.get('kernel_debug_events'):raise ValueError('Reset globals repair checkpoint mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R6)+u.reg_read(UC_ARM_REG_R5),True,4).get('physical_address')!='0x902830':raise ValueError('Unexpected reset store')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 module=importlib.reload(donor_gcc_config)
 type(m).access.__globals__['MASKS']=module.MASKS
 g['out']['sdcc_reset_globals_repair']=dict(checkpoint=g['kernel_instruction_estimate'],scope='Host dispatch repair: restored accessor retained older mask globals; CPU and failed reset store unchanged')
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 path.rename(path.with_suffix('.applied.json'))
