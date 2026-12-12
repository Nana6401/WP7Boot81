from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--trace-mobile'", "parser.add_argument('--firmware-mmu',action='store_true',help='Initialize ARMv7 4 KiB firmware identity mappings')\nparser.add_argument('--trace-mobile'")
s=s.replace("nvram_file=root/", "if options.firmware_mmu and not options.phone_derived_map:parser.error('--firmware-mmu requires --phone-derived-map')\nnvram_file=root/")
s=s.replace("system=ram+0x1000;", """mmu_setup=None
if options.firmware_mmu:
    from armv7_mmu import build_identity,install_cpu
    table_base=0x03300000
    # Translate only modeled RAM banks; mapped translation != allocated backing RAM.
    ranges=[(int(bank['start'],16),bank['bytes']) for bank in model['measured_banks']]
    tables,mmu_setup=build_identity(ranges,table_base)
    allocated=ctypes.c_uint64(table_base)
    status=map_library.allocate_pages(ctypes.byref(map_state),2,4,len(tables)//4096,ctypes.byref(allocated))
    if status!=0:raise RuntimeError('Cannot reserve emulator page-table storage: '+hex(status))
    u.mem_map(table_base,len(tables));u.mem_write(table_base,tables)
    mmu_setup['initial_sctlr']=hex(install_cpu(u,table_base))
    mmu_setup['ownership']='Additional BootServicesData reservation in emulator only'
system=ram+0x1000;""")
s=s.replace("out['donor_disk_partitions']=", "out['firmware_mmu']=mmu_setup\nout['donor_disk_partitions']=")
s=s.replace("name='efi-donor-disk-probe.json'", "name='efi-mmu-probe.json' if options.firmware_mmu else 'efi-donor-disk-probe.json'")
p.write_text(s)
