"""Guarded live installation of the ROT AHB branch backend."""
import json,importlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-rot-clock-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('mmcc_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or getattr(m,'clock_model',None) is not None:raise ValueError('ROT branch checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x8 value 0x40001000' or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x40001000 or debug_read(u,0x85c3a1e0,2)!=bytes.fromhex('0160'):raise ValueError('Not reviewed ROT AHB enable store')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008' or m.registers[8]!=0x40000000:raise ValueError('ROT branch control state mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 import qcom_mmcc_config
 module=importlib.reload(qcom_mmcc_config);old=type(m).access;new=module.MmccConfig.access
 if old.__closure__ or new.__closure__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('ROT MMIO ABI mismatch')
 old.__globals__['MASKS']=module.MASKS;old.__code__=new.__code__;old.__defaults__=new.__defaults__
 from mmcc_rot_ahb_clock import RotAhbClock
 m.clock_model=RotAhbClock(g['instruction_clock'].now);m.record['rot_ahb_clock']=m.clock_model.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 g['out']['mmcc_rot_clock_upgrade']=dict(fix=8,checkpoint=g['kernel_instruction_estimate'],scope=m.clock_model.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
