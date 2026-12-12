import json
p=json.load(open('outputs/bootloader/analysis/efi-qcom-percpu-timers-experiment.json'));print('STOP',p['stop_reason'],p['pc'],'kernel',p['kernel_reached']);print('kernel chunks',len(p['kernel_chunk_progress']));q=p['qcom_timer_model'];print('reads',q['reads'],'writes',q['writes']);print('stalls',q['stall_events']);print('accesses',q['accesses'][:12],q['accesses'][-3:]);print('faults',p['faults']);print('debug',p['kernel_debug_events']);print('state',p['kernel_stop_state']['registers'] if p['kernel_stop_state'] else None)

