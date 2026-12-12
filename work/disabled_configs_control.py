"""Guarded addition of finite disabled multimedia configuration writes."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-disabled-configs.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1417189253 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x128 value 0x0' or m.registers[0xf8]&5 or m.registers[0x128]!=0:raise ValueError('Disabled configuration checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000128':raise ValueError('Unexpected native VCODEC parameter write')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 for off in updated.MASKS:m.registers.setdefault(off,0)
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),{k:m.registers[k] for k in before[2]})
 g['out']['disabled_configs_upgrade']=dict(fix=50,checkpoint=g['kernel_instruction_estimate'],scope=__import__('mmcc_disabled_configs').__doc__,cpu_ram_clock_and_old_configuration_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
