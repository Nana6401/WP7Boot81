"""Extend the existing PXO byte model with its disabled divider field."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-dsi-byte-divider.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model'];gate=m.dsi_byte_clock
 if g['kernel_instruction_estimate']!=1417131844 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0xb0 value 0x1000' or gate.requested or gate.running or m.registers[0x90]&5 or m.registers[0xb0]!=0:raise ValueError('Byte divider checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x1000 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x40000b0':raise ValueError('Unexpected divider write')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_dsi_byte_pxo_clock
 updated=importlib.reload(qcom_mmcc_config);model=importlib.reload(mmcc_dsi_byte_pxo_clock).DsiBytePxoClock
 held=type(m).access;held.__globals__['MASKS']=updated.MASKS;held.__globals__['READ_ONLY_CONFIG']=updated.READ_ONLY_CONFIG;held.__code__=updated.MmccConfig.access.__code__
 type(gate).validate.__code__=model.validate.__code__;type(gate).configure=model.configure
 gate.record['scope']=mmcc_dsi_byte_pxo_clock.__doc__
 m.record['read_only_disabled_configuration']={hex(k):v for k,v in updated.READ_ONLY_CONFIG.items()}
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['dsi_byte_divider_upgrade']=dict(fix=44,checkpoint=g['kernel_instruction_estimate'],scope='PXO divider1..16 in NS bits15:12; configure only with root/branch disabled; other source bits and active reconfiguration rejected',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
