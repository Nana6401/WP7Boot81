"""Attach timed VDD_MDP power at the original enable store."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-mdp-power.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['mmcc_model']
 if g['kernel_instruction_estimate']!=1417132339 or g.get('kernel_debug_events') or g['out']['stop_reason']!='Kernel probe: Unmodeled MMCC write 0x190 value 0x11f' or getattr(m,'display_power',None) is not None or m.registers[0x190]!=0x1f:raise ValueError('MDP power checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x11f or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x4000190':raise ValueError('Unexpected MDP power write')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 import qcom_mmcc_config,mmcc_footswitch_status
 updated=importlib.reload(qcom_mmcc_config);power=importlib.reload(mmcc_footswitch_status)
 type(m).access.__code__=updated.MmccConfig.access.__code__;type(m.power_model).status.__code__=power.FootswitchStatus.status.__code__
 from mmcc_mdp_power import MdpPower
 m.display_power=MdpPower(m.registers,g['instruction_clock'].now);m.power_model.mdp=m.display_power;m.record['display_power']=m.display_power.record
 m.power_model.record['timed_domains']=['VDD_MDP'];m.power_model.record['power_transitions_supported']=True;m.power_model.record['scope']=power.__doc__
 m.power_model.record['domains']['VDD_MDP']=dict(control='0x190',status_bit=4,donor_predicate_rva='0x22c38',initial_enabled=False)
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.registers))
 g['out']['mdp_power_upgrade']=dict(fix=46,checkpoint=g['kernel_instruction_estimate'],scope=m.display_power.record['scope'],cpu_ram_clock_and_existing_device_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
