"""Extend the existing PXO escape model with its disabled divider field."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-dsi-root-divider.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model'];gate=m.dsi_pxo_clock
 if g['kernel_instruction_estimate']!=1417131393 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x54 value 0x4000' or gate.requested or gate.running or m.registers[0x4c]&5 or m.registers[0x54]!=0:raise ValueError('Escape divider checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x4000 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000054':raise ValueError('Unexpected divider write')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_dsi_pxo_clock
 updated=importlib.reload(qcom_mmcc_config);model=importlib.reload(mmcc_dsi_pxo_clock).DsiPxoClock
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 type(gate).validate.__code__=model.validate.__code__;type(gate).configure=model.configure
 gate.record['scope']=mmcc_dsi_pxo_clock.__doc__
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['dsi_root_divider_upgrade']=dict(fix=42,checkpoint=g['kernel_instruction_estimate'],scope='PXO dividers1..4 in NS bits15:14, zero MD; predivider changes only while disabled, unused M/N reset pulses may preserve active PXO output',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
