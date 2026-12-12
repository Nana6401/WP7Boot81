"""Install SDC HCLK gates on the stopped retained platform."""
import json,importlib
from pathlib import Path
from checkpoint_codec import architectural_state
from arm_fault_diagnostics import describe_mapping
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R1
PLAN=Path(__file__).resolve().parent/'live-sdc-hclk-gates.json'
def apply_plan(g):
 if not PLAN.exists():return
 json.loads(PLAN.read_text());u=g['u'];m=g['gcc_config_model']
 if g['kernel_instruction_estimate']!=1434538525 or g.get('kernel_debug_events') or hasattr(m,'sdc_hclk') or m.values[0x2820]!=0x40:raise ValueError('SDC HCLK checkpoint mismatch')
 if u.reg_read(UC_ARM_REG_PC)!=0x85c3a1e0 or u.reg_read(UC_ARM_REG_R1)!=0x50 or describe_mapping(u,u.reg_read(UC_ARM_REG_R0),True,4).get('physical_address')!='0x902820':raise ValueError('Unexpected SDC HCLK store')
 before=(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 import donor_gcc_config
 updated=importlib.reload(donor_gcc_config).GccConfig
 for name in ('read','write'):getattr(type(m),name).__code__=getattr(updated,name).__code__
 from gcc_sdc_hclk import SdcHclk
 m.sdc_hclk=SdcHclk(m.values,g['instruction_clock'].now);m.record['sdc_hclk']=m.sdc_hclk.record
 g['out']['sdc_hclk_upgrade']=dict(fix=53,checkpoint=g['kernel_instruction_estimate'],scope=m.sdc_hclk.record['scope'])
 assert before==(architectural_state(u),g['instruction_clock'].now(),dict(m.values))
 PLAN.rename(PLAN.with_suffix('.applied.json'))
