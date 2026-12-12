"""Add disabled multimedia PLLs at a checked original mode-register read."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-disabled-pll.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1387484814 or g.get('kernel_debug_events') or hasattr(m,'pll_model') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC read 0x338 value 0x0':raise ValueError('MMCC PLL checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x4000338':raise ValueError('Unexpected MMCC PLL read')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 module=importlib.reload(qcom_mmcc_config)
 type(m).access.__code__=module.MmccConfig.access.__code__
 from mmcc_disabled_pll import MmccDisabledPll
 m.pll_model=MmccDisabledPll();m.record['disabled_plls']=m.pll_model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 g['out']['mmcc_disabled_pll_upgrade']=dict(fix=24,checkpoint=g['kernel_instruction_estimate'],scope=m.pll_model.record['scope'],cpu_ram_clock_and_existing_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
