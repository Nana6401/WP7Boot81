from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--stop-after-clock-init'", "parser.add_argument('--demand-ram-backing',action='store_true',help='Back only declared ordinary RAM on data-access faults after firmware exit; no MMIO/protection bypass')\nparser.add_argument('--stop-after-clock-init'",1)
s=s.replace("if options.stop_after_clock_init and not", "if options.demand_ram_backing and not options.phone_derived_map:parser.error('Demand RAM requires the explicit memory model')\nif options.stop_after_clock_init and not",1)
needle='def invalid(uc,access,address,size,value,data):'
code='''demand_ram=None
if options.demand_ram_backing:
    from demand_ram import DemandRam
    demand_ram=DemandRam([(d['physical_start'],d['pages']*4096) for d in model['descriptors'] if d['type']==7])
'''
s=s.replace(needle,code+needle,1).replace(needle+'\n    record=',needle+"\n    if demand_ram is not None and firmware_exited and demand_ram.try_back(uc,access,address,size):return True\n    record=",1)
s=s.replace("out['kernel_instruction_estimate']=", "out['demand_ram_backing']=dict(enabled=options.demand_ram_backing,pages=len(demand_ram.pages) if demand_ram else 0,bytes=len(demand_ram.pages)*4096 if demand_ram else 0,first_pages=[hex(x) for x in sorted(demand_ram.pages)[:16]] if demand_ram else [])\nout['kernel_instruction_estimate']=",1);p.write_text(s)
