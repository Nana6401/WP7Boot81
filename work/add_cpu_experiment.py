from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s=s.replace("parser.add_argument('--kernel-instructions'", "parser.add_argument('--experiment-skip-cpu-gates',action='store_true',help='Offline only: bypass three verified donor MMFR conditional branches; missing CPU semantics are NOT supplied')\nparser.add_argument('--kernel-instructions'",1)
s=s.replace("if options.kernel_instructions and not options.exit_boot_services:","if options.experiment_skip_cpu_gates and (not options.kernel_instructions or not options.report_name):parser.error('CPU experiment requires bounded kernel execution and a separate report name')\nif options.kernel_instructions and not options.exit_boot_services:",1)
s=s.replace('kernel_debug_events=[]','kernel_debug_events=[]\ncpu_gate_experiment=[]',1)
needle="    image_base=int(kernel_entry['image_base'],16)"
replacement=needle+'''
    if options.experiment_skip_cpu_gates:
        # Emulator control only. Preserve all donor bytes and actual CP15 ID values.
        expected={0x23918a:'c1f0b683',0x23919a:'c1f0ae83',0x2391aa:'c1f0a683'}
        for gate,encoding in expected.items():
            assert debug_read(u,image_base+gate,4).hex()==encoding,'Donor gate byte mismatch'
        def skip_cpu_gate(uc,address,size,rva):
            cpu_gate_experiment.append(dict(rva=hex(rva),original_bytes=expected[rva],action='emulator PC skips conditional branch; no CPU capability implemented',r3=hex(uc.reg_read(UC_ARM_REG_R3))))
            uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
        for gate in expected:
            u.hook_add(UC_HOOK_CODE,skip_cpu_gate,gate,begin=image_base+gate,end=image_base+gate)
'''
s=s.replace(needle,replacement,1);s=s.replace("out['kernel_debug_events']=kernel_debug_events", "out['cpu_gate_experiment']=dict(enabled=options.experiment_skip_cpu_gates,scope='Emulator-only branch bypass; not a CPU compatibility fix or flashable patch',events=cpu_gate_experiment)\nout['kernel_debug_events']=kernel_debug_events",1);p.write_text(s)
