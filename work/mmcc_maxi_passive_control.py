"""State-preserving passive MAXI configuration extension and user review guard."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-mmcc-maxi-passive-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('mmcc_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or m.registers.get(0x18)!=0x207f8:raise ValueError('Passive MAXI upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x18 value 0x287f8' or u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x287f8 or debug_read(u,0x85c3a1e0,4)!=bytes.fromhex('01607047'):raise ValueError('Not reviewed MAXI HWCG store')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000018':raise ValueError('MAXI mapping mismatch')
 native=g.get('native_observer')
 if native is None or g['kernel_instruction_target']!=1750000000 or native.header.target!=1750000000 or p['target']!=1500000000:raise ValueError('Unexpected user target state')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 import qcom_mmcc_config
 old=qcom_mmcc_config.MASKS[0x18];new=importlib.reload(qcom_mmcc_config)
 if old!=0x207f8 or new.MASKS[0x18]!=0x3aff9:raise ValueError('Unexpected passive MAXI masks')
 m.record.setdefault('configuration_masks',{})['0x18']='0x3aff9'
 g['kernel_instruction_target']=p['target'];native.header.target=p['target']
 g['out']['instruction_target']=dict(target=p['target'],installed_at=g['kernel_instruction_estimate'],reason='User requested stop at 1.5 billion when more than three fixes are required',scope='Host TB stopping guard only; no guest CPU/data changes')
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),dict(m.registers),list(m.record['errors']))
 g['out']['mmcc_maxi_passive_upgrade']=dict(fix=4,checkpoint=g['kernel_instruction_estimate'],mask='0x3aff9',scope='Reference MAXI HWCG/retention configuration only; active branch bits 18+ and status remain unsupported',cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
