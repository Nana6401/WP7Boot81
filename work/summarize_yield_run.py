import json
p=json.load(open('outputs/bootloader/analysis/efi-kernel-yield-experiment.json'));print(json.dumps({k:p.get(k) for k in ['stop_reason','pc','yield_hint_emulation','kernel_stop_state']},indent=2)[:4000]);print('chunks',len(p['kernel_chunk_progress']));print('last blocks',p['kernel_blocks'][-6:]);print('HAL',p.get('hal_acpi_state'))
