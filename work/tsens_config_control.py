"""Checkpoint-bound state-preserving TSENS configuration implementation upgrade."""
import json,importlib,inspect
from pathlib import Path
from checkpoint_codec import architectural_state
from armv7_mmu import debug_read
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_SP
PLAN=Path(__file__).resolve().parent/'live-tsens-config-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text());u=g['u'];m=g.get('tsens_model')
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events') or m is None or hasattr(m,'config'):raise ValueError('TSENS config upgrade checkpoint mismatch')
 if g['out']['stop_reason']!='Kernel probe: Unmodeled GCC/TSENS read 0x3640' or u.reg_read(UC_ARM_REG_PC)!=int(p['pc'],16):raise ValueError('Not the reviewed TSENS configuration read')
 if debug_read(u,u.reg_read(UC_ARM_REG_PC),2)!=bytes.fromhex('0368') or u.reg_read(UC_ARM_REG_R0)!=int(p['address'],16):raise ValueError('TSENS native load changed')
 if m.control!=0 or m.record['reads'] or m.record['writes']:raise ValueError('Expected pristine disabled virtual sensor')
 before=(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),m.control,m.threshold,m.status_control,list(m.codes),m.ready_at)
 import qcom_tsens
 new=importlib.reload(qcom_tsens).Tsens;cls=type(m)
 for name in ('__init__','read','write'):
  old,updated=getattr(cls,name),getattr(new,name)
  if old.__closure__ or updated.__closure__ or old.__globals__ is not updated.__globals__ or inspect.signature(old)!=inspect.signature(updated):raise ValueError('TSENS upgrade ABI mismatch')
 for name in ('__init__','read','write'):
  old,updated=getattr(cls,name),getattr(new,name);old.__code__=updated.__code__;old.__defaults__=updated.__defaults__
 m.config=0;m.record['config']=0
 assert before==(architectural_state(u),g['instruction_clock'].now(),debug_read(u,u.reg_read(UC_ARM_REG_SP),32),m.control,m.threshold,m.status_control,list(m.codes),m.ready_at)
 g['out']['tsens_config_upgrade']=dict(fix=1,checkpoint=g['kernel_instruction_estimate'],offset='0x3640',accepted_values=[0,155],origin='Explicit zero initial virtual latch; donor programs 0x9b; no physical reset-state claim',cpu_ram_clock_and_existing_sensor_state_unchanged=True)
 PLAN.rename(PLAN.with_suffix('.applied.json'))
