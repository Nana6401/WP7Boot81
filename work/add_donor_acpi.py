from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace("parser.add_argument('--phone-derived-map'", "parser.add_argument('--donor-acpi',action='store_true',help='Install donor Lumia 520 ACPI in the offline firmware handoff; not Lumia 800 hardware tables')\nparser.add_argument('--phone-derived-map'",1)
s=s.replace("if options.firmware_mmu and not", "if options.donor_acpi and not options.phone_derived_map:parser.error('Donor ACPI requires managed firmware memory')\nif options.firmware_mmu and not",1)
needle="header(system,0x5453595320494249,72)"
code='''acpi_configuration=None
if options.donor_acpi:
    from donor_acpi import build_donor_acpi
    acpi_bytes,facs_bytes,acpi_configuration=build_donor_acpi(root/'outputs/extracted/lumia520-plat/ACPI')
    for start,payload,kind in [(0x03200000,acpi_bytes,9),(0x03220000,facs_bytes+bytes(4096-len(facs_bytes)),10)]:
        allocated=ctypes.c_uint64(start)
        status=map_library.allocate_pages(ctypes.byref(map_state),2,kind,len(payload)//4096,ctypes.byref(allocated))
        assert status==0,'Cannot reserve ACPI firmware memory'
        u.mem_map(start,len(payload));u.mem_write(start,payload)
    config=ram+0x9000
    u.mem_write(config,uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le+struct.pack('<I',0x03200000))
    put(system+64,1);put(system+68,config)
'''
s=s.replace(needle,code+needle,1);s=s.replace("out['kernel_stop_state']=kernel_stop_state", "out['donor_acpi']=acpi_configuration\nout['kernel_stop_state']=kernel_stop_state",1);p.write_text(s)
