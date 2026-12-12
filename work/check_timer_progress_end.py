import json
p=json.load(open('outputs/bootloader/analysis/efi-kernel-timer-progress-experiment.json'));print(p['stop_reason']);print(p['cycle_counter_model']);print(p['yield_hint_emulation']);print(p['hal_acpi_state']);print(p['kernel_stop_state']['registers']);print(p['kernel_blocks'][-5:])
