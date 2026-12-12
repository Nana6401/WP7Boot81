from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--host-rng'","parser.add_argument('--emulated-nvram',action='store_true',help='Use separate PC-only persistent firmware-variable store')\nparser.add_argument('--host-rng'")
s=s.replace('input_library=None', """nvram_file=root/'work/emulated-nvram.json'
nvram=json.loads(nvram_file.read_text()) if options.emulated_nvram and nvram_file.exists() else {}
input_library=None""")
start=s.index("        if services[address]=='RuntimeServices.GetVariable'")
end=s.index("        if services[address].startswith('ConsoleOut.')",start)
s=s[:start]+'''        if services[address] in ('RuntimeServices.GetVariable','RuntimeServices.SetVariable') and options.console_input:
            name_pointer,guid_pointer,a,b=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if name_pointer and guid_pointer:
                variable_name=read_text(name_pointer)
                vendor_guid=str(uuid.UUID(bytes_le=bytes(u.mem_read(guid_pointer,16))))
                request.update(variable_name=variable_name,vendor_guid=vendor_guid)
                key=vendor_guid+':'+str(variable_name)
                if variable_name and services[address].endswith('.GetVariable') and b:
                    record=nvram.get(key) if options.emulated_nvram else None
                    if record is None:status=0x8000000e
                    else:
                        payload=bytes.fromhex(record['data'])
                        capacity=struct.unpack('<I',u.mem_read(b,4))[0]
                        pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
                        put(b,len(payload))
                        if a:put(a,record['attributes'])
                        if capacity<len(payload):status=0x80000005
                        elif not pointer:status=0x80000002
                        else:u.mem_write(pointer,payload);status=0
                elif variable_name and services[address].endswith('.SetVariable') and options.emulated_nvram:
                    pointer=struct.unpack('<I',u.mem_read(u.reg_read(UC_ARM_REG_SP),4))[0]
                    if a&~7:status=0x80000003
                    elif b>65536:status=0x80000009
                    elif b==0 or a==0:
                        status=0 if key in nvram else 0x8000000e
                        nvram.pop(key,None)
                    elif not (a&2) or not pointer:status=0x80000002
                    elif key in nvram and nvram[key]['attributes']!=a:status=0x80000002
                    else:
                        nvram[key]=dict(attributes=a,data=bytes(u.mem_read(pointer,b)).hex());status=0
                    if status==0:nvram_file.write_text(json.dumps(nvram,indent=2))
                    request.update(attributes=hex(a),byte_count=b)
                elif services[address].endswith('.SetVariable'):
                    u.emu_stop();return
            request.update(implemented='Separate PC-only emulated variable store' if options.emulated_nvram else 'Empty read-only emulator variable store; no phone SecureBoot state asserted',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
''' + s[end:]
s=s.replace("out['host_rng']=", "out['emulated_nvram']=options.emulated_nvram\nout['host_rng']=")
s=s.replace("name='efi-host-rng-probe.json'", "name='efi-nvram-probe.json' if options.emulated_nvram else 'efi-host-rng-probe.json'")
p.write_text(s)
