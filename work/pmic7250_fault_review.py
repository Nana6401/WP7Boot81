"""Read-only inspection of a stopped host fault-accounting boundary."""
def apply(g):
 from collections import Counter
 from bugcheck_observer import active
 faults=g['translation_abort_events'];recent=faults[-64:]
 return {'count':g['kernel_instruction_estimate'],'stop':g['out']['stop_reason'],'limit':g['options'].max_native_faults,'events':len(faults),'recent_kinds':dict(Counter(e.get('fault_kind') for e in recent)),'recent_completed':sum(bool(e.get('native_retry',{}).get('completed')) for e in recent),'last':faults[-1],'debug_events':len(g.get('kernel_debug_events',[])),'bugcheck_active':active(g)}
