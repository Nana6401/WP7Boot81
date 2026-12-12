from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--experiment-local-tlbi'", "parser.add_argument('--experiment-no-hw-debug',action='store_true',help='Offline only: guest-RAM fallback sets per-CPU hardware breakpoint/watchpoint counts to zero')\nparser.add_argument('--experiment-local-tlbi'",1)
s=s.replace('if options.experiment_local_tlbi and not',"if options.experiment_no_hw_debug and not options.experiment_skip_cpu_gates:parser.error('Debug fallback requires the separately labeled CPU experiment')\nif options.experiment_local_tlbi and not",1)
s=s.replace('local_tlbi_experiment=[]','local_tlbi_experiment=[]\ndebug_disabled_experiment=[]',1)
needle='    if options.experiment_local_tlbi:\n'
code='''    if options.experiment_no_hw_debug:
        from armv7_mmu import debug_translate
        plan=json.loads((root/'outputs/driver-port/cpu-experiments/debug-disabled-plan.json').read_text())
        replacement=bytes.fromhex(plan['replacement'])
        for site in plan['sites']:
            address=image_base+int(site['rva'],16)
            assert debug_read(u,address,len(replacement)).hex()==site['original'],'Debug fallback donor byte mismatch'
            u.mem_write(debug_translate(u,address),replacement)
            record=dict(site,replacement=replacement.hex(),scope=plan['scope'],executions=[])
            debug_disabled_experiment.append(record)
            def debug_fallback_hit(uc,pc,size,record):
                thread=uc.cpr_read(15,0,13,0,4,0,False)
                record['executions'].append(dict(thread_pointer=hex(thread),per_cpu_base=hex(thread&~4095),caller_lr=hex(uc.reg_read(UC_ARM_REG_LR))))
            u.hook_add(UC_HOOK_CODE,debug_fallback_hit,record,begin=address,end=address)
        u.ctl_flush_tb()
'''
s=s.replace(needle,code+needle,1);s=s.replace("out['local_tlbi_experiment']=", "out['debug_disabled_experiment']=debug_disabled_experiment\nout['local_tlbi_experiment']=",1);p.write_text(s)
