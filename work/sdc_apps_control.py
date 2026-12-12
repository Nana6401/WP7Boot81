"""Install SDC APPS clocks on the stopped retained platform."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-sdc-apps.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=1434541866 or g.get('kernel_debug_events') or hasattr(m,'sdc_apps') or m.values[0x282c]!=0:raise ValueError('SDC HCLK checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x800 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x90282c':raise ValueError('Unexpected SDC HCLK store')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 updated=importlib.reload(donor_gcc_config).GccConfig
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(updated,name).__code__
 from gcc_sdc_apps import SdcApps
 m.sdc_apps=SdcApps(m.values,g['instruction_clock'].now,m.pll_model.vote_backend);m.record['sdc_apps']=m.sdc_apps.record
 g['out']['sdc_apps_upgrade']=dict(fix=54,checkpoint=g['kernel_instruction_estimate'],scope=m.sdc_apps.record['scope'])
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 PLAN.rename(PLAN.with_suffix('.applied.json'))


def apply_disable_plan(g):
 path=PLAN.with_name('live-sdc-disable-5000m.json')
 if not path.exists():return
 from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R3,UC_ARM_REG_R7,UC_ARM_REG_LR
 from checkpoint_codec import architectural_state,device_fingerprints
 from arm_fault_diagnostics import describe_mapping
 u=g['u'];m=g['gcc_config_model'].sdc_apps
 if json.loads(path.read_text())!={'count':4975266155} or g['kernel_instruction_estimate']!=4975266155 or u.reg_read(UC_ARM_REG_PC)!=0x81652978 or u.reg_read(UC_ARM_REG_R3)!=0xfc005b or m.registers[0x282c]!=0xfc0b5b or g.get('kernel_debug_events'):raise ValueError('SDC disable boundary mismatch')
 if describe_mapping(u,u.reg_read(UC_ARM_REG_R7)+u.reg_read(UC_ARM_REG_LR),True,4).get('physical_address')!='0x90282c':raise ValueError('SDC disable mapping mismatch')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 source=__import__('importlib').reload(__import__('gcc_sdc_apps'));type(m).write.__code__=source.SdcApps.write.__code__
 assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 path.rename(path.with_suffix('.applied.json'))
