"""Reviewed, checkpoint-bound IRQ allowance extension; never reset guest history."""
import json,hashlib
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-irq-budget-plan.json'
def digest(faults):return hashlib.sha256(json.dumps(faults,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def apply_plan(g,path=None):
 path=Path(path) if path is not None else PLAN
 if not path.exists():return
 p=json.loads(path.read_text());events=g['timer_irq_events'];options=g['options'];m=g['gic_model']
 if g['kernel_instruction_estimate']!=p['expected_estimate'] or g.get('kernel_debug_events'):raise ValueError('IRQ budget checkpoint/debug mismatch')
 if g['out']['stop_reason'] not in ('Bounded timer IRQ delivery limit reached','Kernel probe: Bounded timer IRQ delivery limit reached'):raise ValueError('Not an IRQ delivery guard stop')
 old=p['old_limit'];new=p['new_limit']
 if type(old) is not int or type(new) is not int or not old<new<=16384 or new>old*2 or options.max_timer_irqs!=old or len(events)!=old:raise ValueError('IRQ allowance is not a bounded monotonic extension')
 if digest(g['out']['faults'])!=p['reviewed_host_fault_history_sha256']:raise ValueError('Host fault history differs from reviewed checkpoint')
 if len(events)<128 or any(e.get('irq')!=18 for e in events[-128:]):raise ValueError('Recent IRQ history is not the reviewed timer source')
 if m.acknowledgements.count(51)!=p['reviewed_rpm_irq_count'] or g['rpm_model'].ctrl[15] or len(m.acknowledgements)!=len(events) or not len(events)-1<=len(m.eois)<=len(events):raise ValueError('IRQ acknowledgement/completion or RPM history changed')
 if m.next_irq()!=18:raise ValueError('Guard was not reached with a pending modeled timer IRQ')
 options.max_timer_irqs=new
 g['out']['host_irq_budget']=dict(checkpoint=g['kernel_instruction_estimate'],old_limit=old,new_limit=new,reviewed_host_fault_history_sha256=p['reviewed_host_fault_history_sha256'],historical_rpm_irq_entries=p['reviewed_rpm_irq_count'],scope='Host allowance only; no IRQ history reset, CPU change, source acknowledgement, guest timer or clock change')
 path.rename(path.with_name('live-irq-budget-plan.applied.json'))
