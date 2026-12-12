"""Guarded live installation of a finite disabled clock-query profile."""
import json,importlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-clock-query-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('gcc_config_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or 'read_only_disabled_configuration' in m.record:raise ValueError('GCC query upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled donor GCC configuration 0x2928 value 0x0' or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or debug_read(u,u.reg_read(UC_ARM_REG_PC),2)!=bytes.fromhex('0368'):raise ValueError('Not the reviewed native clock query')
 mapping=describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4)
 if mapping.get('physical_address')!='0x902928':raise ValueError('Unexpected GCC query mapping')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values),list(m.record['errors']),m.sensor.control,m.sensor.config)
 import donor_gcc_config
 new=importlib.reload(donor_gcc_config).GccConfig;cls=type(m)
 for name in ('__init__','access','read','write'):
  old,updated=getattr(cls,name),getattr(new,name)
  if old.__closure__ or updated.__closure__ or old.__globals__ is not updated.__globals__ or inspect.signature(old)!=inspect.signature(updated):raise ValueError('GCC query ABI mismatch')
 from gcc_clock_queries import REGISTERS
 if set(REGISTERS)&set(m.values):raise ValueError('GCC query profile overlaps existing configuration')
 for name in ('__init__','access','read','write'):
  old,updated=getattr(cls,name),getattr(new,name);old.__code__=updated.__code__;old.__defaults__=updated.__defaults__
 m.values.update({k:0 for k in REGISTERS});m.record['read_only_disabled_configuration']={hex(k):v for k,v in REGISTERS.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:m.values[k] for k in before[3]},list(m.record['errors']),m.sensor.control,m.sensor.config)
 g['out']['gcc_clock_query_upgrade']=dict(fix=2,checkpoint=g['kernel_instruction_estimate'],register_count=len(REGISTERS),scope='Explicit disabled NS/MD configuration profile only; no clock-ready/PLL/halt/output backend',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
