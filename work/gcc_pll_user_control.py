"""Upgrade only inactive PLL parameter latches at a checked donor store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-pll-user.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g['gcc_config_model'].pll_model
 if g['kernel_instruction_estimate']!=1387483987 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled donor GCC configuration 0x3170 value 0x0':raise ValueError('Inactive PLL checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or debug_read(u,0x85c3a1d0,2)!=bytes.fromhex('0368') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x903170' or m.values[0x3160]!=0 or 0x3170 in m.values:raise ValueError('Unexpected inactive PLL programming')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values))
 import gcc_disabled_pll
 module=importlib.reload(gcc_disabled_pll)
 held=type(m).write;updated=module.DisabledPllBank.write
 held.__code__=updated.__code__;held.__globals__['PLLS']=module.PLLS
 m.values.update({b+16:0 for b,status in module.PLLS.values()})
 m.record.setdefault('writes',[])
 m.record['scope']=module.__doc__
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:v for k,v in m.values.items() if k not in [b+16 for b,status in module.PLLS.values()]})
 g['out']['gcc_pll_user_upgrade']=dict(fix=18,checkpoint=g['kernel_instruction_estimate'],scope=module.__doc__,cpu_ram_clock_and_existing_values_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
