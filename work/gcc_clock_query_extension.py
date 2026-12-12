"""Stopped-CPU extension of the explicit disabled GCC query scenario."""
import json,importlib,hashlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-query-extension.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('gcc_config_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or g['out']['stop_reason']!='Kernel probe: Unmodeled donor GCC configuration 0x2e80 value 0x0':raise ValueError('GCC extension checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or debug_read(u,0x85c3a1d0,2)!=bytes.fromhex('0368') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x902e80':raise ValueError('Not reviewed PRNG configuration query')
 path=Path(__file__).resolve().parent/'gcc_clock_queries.py'
 if hashlib.sha256(path.read_bytes()).hexdigest()!=p['source_sha256']:raise ValueError('Unreviewed GCC query table')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values),list(m.record['errors']))
 old=set(type(m).access.__globals__['READ_ONLY_CONFIG'])
 import gcc_clock_queries,donor_gcc_config
 queries=importlib.reload(gcc_clock_queries);module=importlib.reload(donor_gcc_config)
 added=set(queries.REGISTERS)-old
 if sorted(hex(k) for k in added)!=p['added'] or old-set(queries.REGISTERS) or added&set(m.values):raise ValueError('Unexpected GCC query delta')
 for name in ('access','read','write'):
  held=getattr(type(m),name);updated=getattr(module.GccConfig,name)
  if held.__closure__ or updated.__closure__ or inspect.signature(held)!=inspect.signature(updated):raise ValueError('GCC query extension ABI mismatch')
  held.__globals__['READ_ONLY_CONFIG']=queries.REGISTERS;held.__globals__['MASKS']=module.MASKS;held.__code__=updated.__code__;held.__defaults__=updated.__defaults__
 m.values.update({k:0 for k in added});m.record['read_only_disabled_configuration']={hex(k):v for k,v in queries.REGISTERS.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:m.values[k] for k in before[3]},list(m.record['errors']))
 g['out']['gcc_query_extension']=dict(fix=13,checkpoint=g['kernel_instruction_estimate'],added=p['added'],scope='Explicit disabled PRNG and other named NS/MD configuration queries only; no RNG data, output enable, PLL or ready status',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
