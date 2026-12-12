import json
p=json.load(open('outputs/bootloader/analysis/efi-kernel-acpi-corrected-experiment.json'));print(json.dumps(p.get('hal_acpi_state'),indent=2));print('state',json.dumps(p.get('kernel_stop_state'),indent=2)[:2400])
