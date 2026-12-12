"""Install stable disabled PLL state at a verified native mode query."""
import json,importlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-disabled-pll.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('gcc_config_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or getattr(m,'pll_model',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled donor GCC configuration 0x3160 value 0x0':raise ValueError('Disabled PLL checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or debug_read(u,0x85c3a1d0,2)!=bytes.fromhex('0368') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x903160':raise ValueError('Unexpected PLL mode access')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values),list(m.record['errors']))
 import donor_gcc_config
 module=importlib.reload(donor_gcc_config)
 for name in ('read','write'):
  held=getattr(type(m),name);updated=getattr(module.GccConfig,name)
  if held.__closure__ or updated.__closure__ or inspect.signature(held)!=inspect.signature(updated):raise ValueError('PLL query ABI mismatch')
  held.__code__=updated.__code__;held.__defaults__=updated.__defaults__
 from gcc_disabled_pll import DisabledPllBank
 m.pll_model=DisabledPllBank();m.record['disabled_plls']=m.pll_model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values),list(m.record['errors']))
 g['out']['gcc_disabled_pll_upgrade']=dict(fix=16,checkpoint=g['kernel_instruction_estimate'],scope=m.pll_model.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
