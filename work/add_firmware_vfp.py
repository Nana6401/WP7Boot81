from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--cpu-model'", "parser.add_argument('--firmware-vfp-access',action='store_true',help='Model firmware NSACR CP10/CP11 access permission; no feature ID spoof')\nparser.add_argument('--cpu-model'",1)
needle="u.ctl_set_cpu_model({'cortex-a8':UC_CPU_ARM_CORTEX_A8,'cortex-a9':UC_CPU_ARM_CORTEX_A9,'cortex-a15':UC_CPU_ARM_CORTEX_A15}[options.cpu_model])"
s=s.replace(needle,needle+"\nif options.firmware_vfp_access:\n    u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00) # NSACR CP10/CP11 access")
s=s.replace("out['cpu_gate_experiment']=", "out['firmware_vfp_access']=dict(enabled=options.firmware_vfp_access,nsacr=hex(u.cpr_read(15,0,1,1,2,0,False)),scope='Emulator firmware coprocessor access permission, not a physical phone measurement')\nout['cpu_gate_experiment']=",1);p.write_text(s)
