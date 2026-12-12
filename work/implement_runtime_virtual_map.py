from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('kernel_entry=None','kernel_entry=None\nruntime_virtual_map=None')
s=s.replace('global heap_next,stop_reason_override,firmware_exited','global heap_next,stop_reason_override,firmware_exited,runtime_virtual_map')
needle="        if services[address]=='BootServices.ExitBootServices' and options.exit_boot_services:"
s=s.replace(needle,"""        if services[address]=='RuntimeServices.SetVirtualAddressMap' and options.exit_boot_services:
            from arm32_runtime_map import validate_runtime_map,convert_pointer,RuntimeMapError
            from armv7_mmu import debug_read
            length,stride,version,pointer=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000003
            if firmware_exited and runtime_virtual_map is None:
                try:
                    if not pointer or length>0x10000:raise RuntimeMapError(0x80000002,'Invalid virtual-map buffer')
                    payload=debug_read(u,pointer,length)
                    required=[dict(type=map_state.descriptors[i].type,physical_start=map_state.descriptors[i].physical_start,pages=map_state.descriptors[i].pages) for i in range(map_state.count) if map_state.descriptors[i].attributes&0x8000000000000000]
                    mapping=validate_runtime_map(payload,stride,version,required)
                    converted_services={}
                    for index,method in enumerate(runtime_names):
                        if method in ('SetVirtualAddressMap','ConvertPointer'):continue
                        old=struct.unpack('<I',u.mem_read(runtime+24+index*4,4))[0]
                        converted_services[runtime+24+index*4]=(old,convert_pointer(mapping,old))
                    converted_system={}
                    for offset in (24,56,68):
                        old=struct.unpack('<I',u.mem_read(system+offset,4))[0]
                        converted_system[system+offset]=convert_pointer(mapping,old)
                    for location,(old,new) in converted_services.items():
                        put(location,new);services[new]=services[old]
                    for location,new in converted_system.items():put(location,new)
                    header(runtime,0x56524553544e5552,80);header(system,0x5453595320494249,72)
                    runtime_virtual_map=mapping
                    for item in mapping:
                        if item['type']==5:u.hook_add(UC_HOOK_CODE,code,begin=item['virtual_start'],end=item['virtual_start']+item['pages']*4096-1)
                    request['runtime_mapping']=mapping;status=0
                except RuntimeMapError as error:
                    status=error.status;request['validation_error']=str(error)
                except (ValueError,UcError) as error:
                    request['validation_error']=str(error)
                    stop_reason_override='Cannot read guest runtime virtual map'
                    request['implemented']='Stopped without applying unvalidated runtime mapping'
                    u.emu_stop();return
            request.update(implemented='Validate all advertised runtime ranges, convert runtime/system table pointers, refresh CRCs and register virtual trap aliases',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
"""+needle)
s=s.replace("out['firmware_exited']=", "out['runtime_virtual_map']=runtime_virtual_map\nout['firmware_exited']=")
p.write_text(s)
