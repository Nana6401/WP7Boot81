"""Checkpoint-bound addition of one documented MAXI configuration bit."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-maxi-config-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('mmcc_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or m.registers.get(0x18)!=0x7f8:raise ValueError('MAXI upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x18 value 0x207f8' or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x207f8 or debug_read(u,0x85c3a1e0,4)!=bytes.fromhex('01607047'):raise ValueError('Not reviewed MAXI store')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000018':raise ValueError('MAXI mapping mismatch')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 import qcom_mmcc_config
 previous=qcom_mmcc_config.MASKS[0x18];updated=importlib.reload(qcom_mmcc_config)
 if previous!=0x7f8 or updated.MASKS[0x18]!=0x207f8:raise ValueError('Unexpected MAXI mask change')
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 m.record.setdefault('configuration_masks',{})['0x18']='0x207f8'
 g['out']['mmcc_maxi_config_upgrade']=dict(fix=3,checkpoint=g['kernel_instruction_estimate'],offset='0x18',added_mask='0x20000',scope='One latched MAXI configuration field only; active branch enables, clock status and engine execution remain unsupported',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
