"""Install disabled LCC PLL0 inputs at an exact, translated native read."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-lcc-disabled-pll.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['lcc_model']
 if g['kernel_instruction_estimate']!=1387484088 or g.get('kernel_debug_events') or hasattr(m,'pll_model') or g['out']['stop_reason']!='Kernel probe: Unmodeled LCC read 0x0':raise ValueError('LCC PLL checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x28000000':raise ValueError('Unexpected LCC PLL read')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),list(m.record['reads']),list(m.record['errors']))
 import gcc_disabled_pll,qcom_lcc_config
 bank=importlib.reload(gcc_disabled_pll);module=importlib.reload(qcom_lcc_config)
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(module.LccConfig,name).__code__
 m.pll_model=bank.DisabledPllBank({'LCC_PLL0':(0,0x18)});m.record['disabled_pll']=m.pll_model.record;m.record['scope']=module.__doc__
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),list(m.record['reads']),list(m.record['errors']))
 g['out']['lcc_disabled_pll_upgrade']=dict(fix=19,checkpoint=g['kernel_instruction_estimate'],scope=module.__doc__,cpu_ram_clock_and_existing_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
