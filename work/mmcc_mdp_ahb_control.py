"""Install MDP clock gate at an exact original root-enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-mdp-ahb.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1416967523 or g.get('kernel_debug_events') or getattr(m,'mdp_ahb_clock',None) is not None or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x8 value 0x74001400':raise ValueError('MDP gate checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x74001400 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000008' or m.registers[8]!=0x74001000:raise ValueError('Unexpected MDP gate access/input')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 type(m).access.__code__=updated.MmccConfig.access.__code__
 from mmcc_mdp_ahb_clock import MdpAhbClock
 m.mdp_ahb_clock=MdpAhbClock(g['instruction_clock'].now);m.record['mdp_ahb_clock']=m.mdp_ahb_clock.record
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers))
 g['out']['mdp_ahb_clock_upgrade']=dict(fix=31,checkpoint=g['kernel_instruction_estimate'],scope=m.mdp_ahb_clock.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
