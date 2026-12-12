"""Install MDP clock gate at an exact original root-enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-dsi-escape-pxo.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1417116294 or g.get('kernel_debug_events') or getattr(m,'dsi_escape_clock',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0xcc value 0x4':raise ValueError('MDP gate checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=4 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000cc' or m.registers[0xcc]!=0 or m.registers[0x11c]!=0:raise ValueError('Unexpected MDP gate access/input')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 type(m).access.__code__=updated.MmccConfig.access.__code__
 from mmcc_dsi_escape_pxo_clock import DsiEscapePxoClock
 m.dsi_escape_clock=DsiEscapePxoClock(m.registers,g['instruction_clock'].now);m.record['dsi_escape_clock']=m.dsi_escape_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 g['out']['dsi_escape_clock_upgrade']=dict(fix=38,checkpoint=g['kernel_instruction_estimate'],scope=m.dsi_escape_clock.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
