import json
p=json.load(open('outputs/bootloader/analysis/efi-cpu-vfp-access-experiment.json'));print(json.dumps({k:p.get(k) for k in ['stop_reason','cpu_gate_experiment','kernel_debug_events','pc','faults']},indent=2));print('blocks',p['kernel_blocks'][-8:])

