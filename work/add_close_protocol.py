from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('page_allocations={}','page_allocations={}\nprotocol_opens=set()')
s=s.replace("                request['implemented']='Known input protocol lookup; BY_HANDLE/GET/TEST only'", "                if status==0 and attributes!=4:protocol_opens.add((device,guid,agent,controller))\n                request['implemented']='Registry protocol lookup; BY_HANDLE/GET/TEST only'")
s=s.replace("        if services[address]=='BootServices.OpenProtocol'", """        if services[address]=='BootServices.CloseProtocol' and options.console_input:
            device,guid_ptr,agent,controller=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_ptr,16))))
            opened=(device,guid,agent,controller)
            status=0 if opened in protocol_opens else 0x8000000e
            protocol_opens.discard(opened)
            request.update(protocol_guid=guid,implemented='Release tracked nonexclusive protocol open',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.OpenProtocol'""")
p.write_text(s)
