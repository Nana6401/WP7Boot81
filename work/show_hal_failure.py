import json
p=json.load(open('outputs/bootloader/analysis/efi-kernel-long-experiment.json'));print('state',json.dumps(p['kernel_stop_state'],indent=2)[:3500]);print('images',p['mapped_pe_images'])
