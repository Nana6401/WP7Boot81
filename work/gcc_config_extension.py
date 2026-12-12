"""Exact reviewed GCC configuration delta without changing held CPU/device state."""
import json,importlib,inspect,hashlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-gcc-config-extension.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('gcc_config_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or g['out']['stop_reason']!=p['stop']:raise ValueError('GCC configuration checkpoint mismatch')
 pc=u.reg_read(UC_ARM_REG_PC)
 if pc!=int(p['pc'],16) or debug_read(u,pc,2)!=bytes.fromhex('0160' if p['write'] else '0368') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),p['write'],4).get('physical_address')!=hex(0x900000+int(p['offset'],16)):raise ValueError('GCC native access/mapping mismatch')
 source=Path(__file__).resolve().parent/'donor_gcc_config.py'
 if hashlib.sha256(source.read_bytes()).hexdigest()!=p['source_sha256']:raise ValueError('Unreviewed GCC configuration source')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.values),list(m.record['errors']))
 old=dict(type(m).access.__globals__['MASKS'])
 import donor_gcc_config
 module=importlib.reload(donor_gcc_config)
 delta={hex(k):[old.get(k),module.MASKS.get(k)] for k in old.keys()|module.MASKS.keys() if old.get(k)!=module.MASKS.get(k)}
 if delta!=p['changes'] or any(v[1] is None for v in delta.values()):raise ValueError('Unexpected GCC configuration mask delta')
 for name in ('access','read','write'):
  held=getattr(type(m),name);updated=getattr(module.GccConfig,name)
  if held.__closure__ or updated.__closure__ or inspect.signature(held)!=inspect.signature(updated):raise ValueError('GCC configuration ABI mismatch')
  held.__globals__['MASKS']=module.MASKS;held.__globals__['READ_ONLY_CONFIG']=module.READ_ONLY_CONFIG;held.__code__=updated.__code__;held.__defaults__=updated.__defaults__
 for off in module.MASKS:m.values.setdefault(off,0)
 m.record['configuration_masks']={hex(k):hex(v) for k,v in module.MASKS.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),{k:m.values[k] for k in before[3]},list(m.record['errors']))
 g['out'].setdefault('gcc_configuration_extensions',[]).append(dict(fix=p['fix'],checkpoint=g['kernel_instruction_estimate'],changes=delta,scope=p['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True))
 PLAN.rename(PLAN.with_name('live-gcc-config-extension.fix'+str(p['fix'])+'.applied.json'))
