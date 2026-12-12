import json
p=json.load(open('outputs/bootloader/analysis/efi-qcom-gic-timer-experiment.json'));print('GIC',p['gic_register_model']['accesses'][-10:]);print('HAL',p['hal_acpi_state'])
