"""Attach the existing virtual timer wait to the verified QCpep idle WFI."""
import json,importlib
from pathlib import Path
PLAN=Path(__file__).with_name('live-qcpep-wfi-4500m.json')
START=0x85c66178
SIGNATURE=bytes.fromhex('bff36f8fbff34f8f30bf05d1efeeb01fbff36f8f80f300817047')

def apply_plan(g):
 if not PLAN.exists():return
 if json.loads(PLAN.read_text())!={'count':4264931045} or g['kernel_instruction_estimate']!=4264931045 or g.get('kernel_debug_events'):raise ValueError('QCpep WFI checkpoint mismatch')
 from armv7_mmu import debug_read
 from checkpoint_codec import architectural_state,device_fingerprints
 from unicorn import UC_HOOK_CODE
 import arm_wfi_wait
 module=importlib.reload(arm_wfi_wait);m=g['wfi_wait'];u=g['u']
 if debug_read(u,START,len(SIGNATURE))!=SIGNATURE or getattr(m,'additional_sites',None):raise ValueError('QCpep WFI signature or state mismatch')
 if m.waiting or m.seen:raise ValueError('Old WFI still pending')
 before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 for name in ('observe','after_slice'):
  old=getattr(type(m),name);new=getattr(module.WfiWait,name)
  if old.__closure__ or new.__closure__:raise ValueError('WFI callback ABI mismatch')
  old.__code__=new.__code__
 m.additional_sites={0x85c66180:(START,SIGNATURE)}
 u.hook_add(UC_HOOK_CODE,m.observe,begin=0x85c66180,end=0x85c66180)
 assert before[0]==architectural_state(u) and before[2:]==(g['instruction_clock'].now(),g['kernel_instruction_estimate'])
 m.record['additional_sites']=['0x85c66180']
 m.record['additional_scope']='QCpep WFI shares existing timer/GIC wake; no interrupt, instruction count or successful power collapse fabricated'
 PLAN.rename(PLAN.with_suffix('.applied.json'))
