"""Install derived initial footswitch status at the exact stopped query."""
import json,importlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-footswitch-status.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('mmcc_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or getattr(m,'power_model',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC read 0x1a4 value 0x0':raise ValueError('Footswitch status checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1d0 or debug_read(u,0x85c3a1d0,2)!=bytes.fromhex('0368') or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),False,4).get('physical_address')!='0x40001a4':raise ValueError('Unexpected footswitch query')
 if any(m.registers.get(a,0)&0x100 for a in [0x188,0x19c,0x1a0]):raise ValueError('Expected stable disabled virtual rail controls')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 import qcom_mmcc_config
 new=importlib.reload(qcom_mmcc_config);held=type(m).access;updated=new.MmccConfig.access
 if held.__closure__ or updated.__closure__ or inspect.signature(held)!=inspect.signature(updated):raise ValueError('Footswitch status ABI mismatch')
 held.__globals__['MASKS']=new.MASKS;held.__globals__['READ_ONLY_CONFIG']=new.READ_ONLY_CONFIG;held.__code__=updated.__code__;held.__defaults__=updated.__defaults__
 from mmcc_footswitch_status import FootswitchStatus
 m.power_model=FootswitchStatus(m.registers);m.record['footswitch_status']=m.power_model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 g['out']['mmcc_footswitch_status_upgrade']=dict(fix=15,checkpoint=g['kernel_instruction_estimate'],scope=m.power_model.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
