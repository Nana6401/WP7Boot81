"""Inactive MDP bank refresh with unchanged PXO source and disabled M/N."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-mdp-pxo-banks.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model'];gate=m.mdp_clock
 if g['kernel_instruction_estimate']!=1417130862 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0xc8 value 0x0' or m.registers[0xc0]!=0xff0005 or any(m.registers[o] for o in [0xc4,0xc8,0xd0]):raise ValueError('MDP bank checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000c8':raise ValueError('Unexpected native MD refresh')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_mdp_clock
 updated=importlib.reload(qcom_mmcc_config);model=importlib.reload(mmcc_mdp_clock).MdpClock
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 type(gate).validate.__code__=model.validate.__code__;type(gate).configure=model.configure;type(gate).enable_mask=0x805
 gate.record['scope']=mmcc_mdp_clock.__doc__
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['mdp_pxo_banks_upgrade']=dict(fix=41,checkpoint=g['kernel_instruction_estimate'],scope='Zero-only inactive-bank MD refresh, inactive reset pulses and bank select; both banks remain undivided PXO without M/N',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
