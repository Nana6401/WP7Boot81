"""Install MDP clock gate at an exact original root-enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-mdp-axi.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1416971433 or g.get('kernel_debug_events') or getattr(m,'mdp_axi_clock',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x18 value 0x83aff8':raise ValueError('MDP gate checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x83aff8 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000018' or m.registers[0x18]!=0x3aff8:raise ValueError('Unexpected MDP gate access/input')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 type(m).access.__code__=updated.MmccConfig.access.__code__
 from mmcc_mdp_axi_clock import MdpAxiClock
 m.mdp_axi_clock=MdpAxiClock(g['instruction_clock'].now);m.record['mdp_axi_clock']=m.mdp_axi_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 g['out']['mdp_axi_clock_upgrade']=dict(fix=32,checkpoint=g['kernel_instruction_estimate'],scope=m.mdp_axi_clock.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
