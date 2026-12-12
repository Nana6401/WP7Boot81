from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--firmware-vfp-access'", "parser.add_argument('--experiment-local-tlbi',action='store_true',help='Offline single-vCPU experiment: replace two verified broadcast TLB operations with local operations in guest RAM')\nparser.add_argument('--firmware-vfp-access'",1)
s=s.replace("if options.experiment_skip_cpu_gates and", "if options.experiment_local_tlbi and not options.experiment_skip_cpu_gates:parser.error('Local TLBI experiment requires the separately labeled CPU gate experiment')\nif options.experiment_skip_cpu_gates and",1)
s=s.replace('cpu_gate_experiment=[]','cpu_gate_experiment=[]\nlocal_tlbi_experiment=[]',1)
needle="    if options.experiment_skip_cpu_gates:\n"
code='''    if options.experiment_local_tlbi:
        from armv7_mmu import debug_translate
        for rva,original,replacement in [(0xa6afe,'08ee530f','08ee570f'),(0xa6b20,'08ee133f','08ee173f')]:
            address=image_base+rva
            assert debug_read(u,address,4).hex()==original,'TLBI donor byte mismatch'
            physical=debug_translate(u,address)
            u.mem_write(physical,bytes.fromhex(replacement))
            local_tlbi_experiment.append(dict(rva=hex(rva),original=original,replacement=replacement,scope='Guest RAM only, single emulated CPU; no broadcast/coherent-walk capability supplied'))
        u.ctl_flush_tb()
'''
s=s.replace(needle,code+needle,1);s=s.replace("out['firmware_vfp_access']=", "out['local_tlbi_experiment']=local_tlbi_experiment\nout['firmware_vfp_access']=",1);p.write_text(s)
