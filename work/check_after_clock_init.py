import json
p=json.load(open('outputs/bootloader/analysis/efi-after-clock-init.json'));print(p['stop_reason'],p['pc']);print('clock',p['clock_initialization_events']);print('irq',len(p['timer_irq_delivery']['events']),'faults',len(p['faults']),'bugs',len(p['kernel_debug_events']));print('last blocks',p['kernel_blocks'][-4:]);print('kernel base',p['kernel_entry']['image_base'])
