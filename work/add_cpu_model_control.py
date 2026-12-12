from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--kernel-instructions'", "parser.add_argument('--cpu-model',choices=['cortex-a8','cortex-a9','cortex-a15'],default='cortex-a8',help='Explicit emulator CPU control; none is a Lumia Scorpion model')\nparser.add_argument('--kernel-instructions'")
s=s.replace('u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)',"u.ctl_set_cpu_model({'cortex-a8':UC_CPU_ARM_CORTEX_A8,'cortex-a9':UC_CPU_ARM_CORTEX_A9,'cortex-a15':UC_CPU_ARM_CORTEX_A15}[options.cpu_model])")
s=s.replace("cpu_model='Cortex-A8 (not a Lumia Scorpion model)'", "cpu_model=options.cpu_model+' (emulator control, not a Lumia Scorpion model)'")
p.write_text(s)
