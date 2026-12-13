"""Extend one reviewed host diagnostic boundary; retain finite fault stops."""
def apply(g):
 from checkpoint_codec import architectural_state,device_fingerprints
 from bugcheck_observer import active
 faults=g['translation_abort_events'];options=g['options']
 assert g['kernel_instruction_estimate']==7087861381
 assert g['out']['stop_reason']=='Bounded translation-abort delivery limit reached'
 assert options.max_native_faults==16384 and len(faults)==16384
 assert not g.get('kernel_debug_events') and active(g) is None
 assert all(e.get('fault_kind')=='translation' and e.get('native_retry',{}).get('completed') for e in faults[-64:])
 before=(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'],len(faults))
 options.max_native_faults=32768
 assert before==(architectural_state(g['u']),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'],len(faults))
 record={'installed_at':7087861381,'old_limit':16384,'new_limit':32768,'recent_native_retries_completed':64,'scope':'Finite host diagnostic allowance; CPU, RAM, guest page tables, devices, clocks and instruction count unchanged'}
 g['out']['host_fault_budget_7250m']=record
 return record
