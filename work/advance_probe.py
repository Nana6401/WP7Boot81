from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("        if services[address]=='BootServices.CloseProtocol'", """        if services[address]=='BootServices.LocateProtocol' and options.console_input:
            guid_ptr,registration,interface=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2]]
            status=0x80000002
            if guid_ptr and interface and not registration:
                guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_ptr,16))))
                matches=[v for (h,g),v in protocol_registry.items() if g==guid]
                status=0 if matches else 0x8000000e
                if matches:put(interface,matches[0])
                request['protocol_guid']=guid
            request.update(implemented='Explicit protocol registry lookup',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.CloseProtocol'""")
p.write_text(s)
p=Path('work/verify_build.py');s=p.read_text().replace("'smem_ram','efi_memory_map'","'smem_ram','efi_memory_map','efi_input_queue'")
s=s.replace("('memory_host.dll',[", "('input_host.dll',[source/'efi_input_queue.c',root/'work/input_host_exports.c'],'input_dll_entry'),\n    ('memory_host.dll',[")
p.write_text(s)
