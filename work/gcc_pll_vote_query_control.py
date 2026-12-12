"""Expose explicitly absent votes without permitting unmodeled PLL activation."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-pll-vote-query.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['gcc_config_model'].pll_model
 if g['kernel_instruction_estimate']!=1387947823 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled donor GCC configuration 0x34c0 value 0x0':raise ValueError('PLL vote checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x9034c0':raise ValueError('Unexpected vote read')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values))
 import gcc_disabled_pll
 module=importlib.reload(gcc_disabled_pll)
 for name in ('owns','read','write'):getattr(type(m),name).__code__=getattr(module.DisabledPllBank,name).__code__
 m.record['external_votes']=0
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values))
 g['out']['gcc_pll_vote_query_upgrade']=dict(fix=27,checkpoint=g['kernel_instruction_estimate'],scope='Read-only zero external votes; every vote command rejected without changing state',cpu_ram_clock_and_existing_values_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
