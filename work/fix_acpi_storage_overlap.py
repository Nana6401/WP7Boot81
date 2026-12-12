from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('config=ram+0x9000','config=ram+0xe000')
s=s.replace("u.mem_write(config,uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le+struct.pack('<I',0x03200000))\n    put(system+64,1)","u.mem_write(config,uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le+struct.pack('<I',0x03200000))\n    put(system+64,1)")
needle='kernel_stop_state=None'
code='''hal_acpi_state=None
if kernel_entry is not None and options.kernel_instructions:
    from armv7_mmu import debug_read
    for imported_dll in kernel_pe.DIRECTORY_ENTRY_IMPORT:
        if imported_dll.dll.lower()!=b'hal.dll':continue
        for imported in imported_dll.imports:
            if imported.name!=b'HalInitSystem':continue
            try:
                iat=int(kernel_entry['image_base'],16)+imported.address-kernel_pe.OPTIONAL_HEADER.ImageBase
                init=struct.unpack('<I',debug_read(u,iat,4))[0]
                hal_base=(init&~1)-0x2b038
                hal_acpi_state=dict(image_base=hex(hal_base),hal_init_pointer=hex(init),globals={})
                for label,rva,size in [('HalpNumaInitializationComplete',0x1eaa0,4),('HalpInterruptMaxProcessors',0x1e960,4),('HalpAcpiTablePointers',0x1e924,16)]:
                    hal_acpi_state['globals'][label]=debug_read(u,hal_base+rva,size).hex()
            except (ValueError,UcError,struct.error):pass
out['hal_acpi_state']=hal_acpi_state
'''
s=s.replace(needle,code+needle,1)
# Assert at actual boot entry, after all handles/protocol slots were constructed.
needle='heap_next=ram+0x20000'
s=s.replace(needle,"if options.donor_acpi:\n    assert bytes(u.mem_read(ram+0xe000,16))==uuid.UUID('8868e871-e4f1-11d3-bc22-0080c73c8881').bytes_le,'ACPI configuration entry overwritten during firmware initialization'\n"+needle,1)
p.write_text(s)
