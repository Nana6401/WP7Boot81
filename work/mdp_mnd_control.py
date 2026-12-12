"""Upgrade the held MDP clock in place to banked8-bit M/N operation."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-mdp-mnd.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model'];old=m.mdp_clock
 if g['kernel_instruction_estimate']!=1417176819 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0xc8 value 0x200' or m.registers[0xc8]!=0 or m.mdp_lut_clock.parent is not old:raise ValueError('MDP M/N checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x200 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000c8':raise ValueError('Unexpected native MDP MD write')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers),old.requested,old.running,old.pending,old.deadline)
 import qcom_mmcc_config
 updated=importlib.reload(qcom_mmcc_config)
 from mmcc_mdp_mnd_clock import MdpMndClock
 old.__class__=MdpMndClock;old.pll_bank=m.pll_model;old.pll8=g['gcc_config_model'].pll_model.vote_backend;old.signature=old.decode(m.registers[0xc0]) if old.requested else None
 old.record['scope']=__import__('mmcc_mdp_mnd_clock').__doc__
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers),old.requested,old.running,old.pending,old.deadline)
 assert m.mdp_lut_clock.parent is old
 g['out']['mdp_mnd_upgrade']=dict(fix=48,checkpoint=g['kernel_instruction_estimate'],scope=old.record['scope'],cpu_ram_clock_existing_gate_state_and_parent_identity_preserved=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
