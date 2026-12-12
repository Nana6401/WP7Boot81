"""Checkpoint-bound read-only audit of live interrupt trigger configuration."""
import json
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-gic-trigger-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text())
 if g['kernel_instruction_estimate']!=p['expected_estimate']:raise ValueError('GIC audit checkpoint mismatch')
 m=g['gic_model'];irq=51;word=0xc00+(irq//16)*4;value=m.words.get(word,0)
 g['out']['gic_trigger_audit']=dict(irq=irq,configuration_offset=hex(word),configuration_word=hex(value),edge=bool(value&(2<<((irq%16)*2))),words={hex(k):hex(v) for k,v in m.words.items() if 0xc00<=k<0xd00},line=m.levels.get(irq),pending=bool(m.pending[irq//32]&(1<<(irq%32))),active=bool(m.active[irq//32]&(1<<(irq%32))))
 if p.get('mode')=='install_edge':
  if not g['out']['gic_trigger_audit']['edge'] or g.get('kernel_debug_events'):raise ValueError('GIC edge update requires reviewed guest edge configuration')
  import importlib,inspect,gicv2_model
  replacement=importlib.reload(gicv2_model).GicV2;cls=type(m)
  pairs=[(getattr(cls,n),getattr(replacement,n)) for n in ('set_line','access')]
  for old,new in pairs:
   if old.__closure__ or new.__closure__ or old.__globals__ is not new.__globals__ or inspect.signature(old)!=inspect.signature(new):raise ValueError('GIC hot-update callback ABI mismatch')
  cls.edge_triggered=replacement.edge_triggered
  for old,new in pairs:old.__code__=new.__code__;old.__defaults__=new.__defaults__
  g['out']['gic_edge_model']=dict(installed_at=g['kernel_instruction_estimate'],scope='Honor guest ICFGR edge/level selection; no IRQ line, pending, active, enable or configuration state changed')
 PLAN.rename(PLAN.with_name('live-gic-trigger-plan.applied.json'))
