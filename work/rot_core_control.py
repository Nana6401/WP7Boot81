"""Install MDP clock gate at an exact original root-enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-rot-core.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1417184040 or g.get('kernel_debug_events') or getattr(m,'rot_core_clock',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0xe8 value 0x40000000':raise ValueError('MDP gate checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x40000000 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000e8' or m.registers[0xe8]!=0 or m.registers[0xe0]!=0xff0000:raise ValueError('Unexpected MDP gate access/input')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 type(m).access.__globals__['MASKS']=updated.MASKS;type(m).access.__code__=updated.MmccConfig.access.__code__
 from mmcc_rot_core import RotCoreClock
 m.rot_core_clock=RotCoreClock(m.registers,g['instruction_clock'].now,m.pll_model,g['gcc_config_model'].pll_model.vote_backend);m.record['rot_core_clock']=m.rot_core_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 g['out']['rot_core_clock_upgrade']=dict(fix=49,checkpoint=g['kernel_instruction_estimate'],scope=m.rot_core_clock.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
