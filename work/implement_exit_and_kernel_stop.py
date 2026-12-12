from pathlib import Path
p=Path('work/armv7_mmu.py');s=p.read_text();s+='''

def debug_translate(u,address):
    """Read-only ARM32 short-descriptor walk for diagnostics, not a CPU bypass.
    Permission enforcement remains with Unicorn's CPU. Reject long descriptors.
    """
    if not 0<=address<1<<32:raise ValueError('Non-ARM32 virtual address')
    if not u.cpr_read(15,0,1,0,0,0,False)&1:return address
    control=u.cpr_read(15,0,2,0,2,0,False)
    if control&(1<<31):raise ValueError('Long descriptors unsupported by diagnostic walker')
    n=control&7
    upper=n and address>>(32-n)
    which=1 if upper else 0
    if control&(1<<(5 if which else 4)):raise ValueError('Translation walk disabled')
    alignment=14 if which else 14-n
    ttbr=u.cpr_read(15,0,2,0,which,0,False)&~((1<<alignment)-1)
    index=(address>>20)&((1<<(12 if which else 12-n))-1)
    first=struct.unpack('<I',u.mem_read(ttbr+index*4,4))[0]
    if first&3==2:
        mask=0xff000000 if first&(1<<18) else 0xfff00000
        return (first&mask)|(address&(~mask&0xffffffff))
    if first&3!=1:raise ValueError('Invalid first-level descriptor')
    second=struct.unpack('<I',u.mem_read((first&0xfffffc00)+((address>>12)&255)*4,4))[0]
    kind=second&3
    if kind==0:raise ValueError('Invalid second-level descriptor')
    mask=0xffff0000 if kind==1 else 0xfffff000
    return (second&mask)|(address&(~mask&0xffffffff))

def debug_read(u,address,size):
    if size<0 or size>0x100000:raise ValueError('Diagnostic read out of bounds')
    data=bytearray()
    while size:
        length=min(size,4096-(address&4095))
        data.extend(u.mem_read(debug_translate(u,address),length))
        address+=length;size-=length
    return bytes(data)
''';p.write_text(s)
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--report-name'", "parser.add_argument('--exit-boot-services',action='store_true',help='Enable validated offline firmware shutdown and kernel-entry stop')\nparser.add_argument('--report-name'")
s=s.replace("    entries=(Descriptor*len(model['descriptors']))", """    if options.exit_boot_services:
        runtime_descriptors=[]
        for d in model['descriptors']:
            if d['physical_start']==0x03000000 and d['pages']==512:
                for first,pages,kind in [(0x03000000,16,6),(0x03010000,1,5),(0x03011000,495,6)]:
                    item=dict(d);item.update(physical_start=first,pages=pages,type=kind,attributes=d['attributes']|0x8000000000000000)
                    runtime_descriptors.append(item)
            else:runtime_descriptors.append(d)
        model['descriptors']=runtime_descriptors
    entries=(Descriptor*len(model['descriptors']))""")
s=s.replace("    map_library.release_pages.restype=U", "    map_library.release_pages.restype=U\n    map_library.exit_map.argtypes=[ctypes.POINTER(MemoryMap),U]\n    map_library.exit_map.restype=U")
s=s.replace("2,4,len(tables)//4096", "2,6 if options.exit_boot_services else 4,len(tables)//4096")
s=s.replace("mmu_setup['ownership']='Additional BootServicesData reservation in emulator only'", "mmu_setup['ownership']='RuntimeServicesData reservation in emulator only' if options.exit_boot_services else 'Additional BootServicesData reservation in emulator only'")
s=s.replace('protocol_opens=set()', 'protocol_opens=set()\nfirmware_exited=False\nkernel_entry=None')
s=s.replace('    global heap_next,stop_reason_override','    global heap_next,stop_reason_override,firmware_exited')
s=s.replace("        requests.append(request)", """        requests.append(request)
        if firmware_exited and (services[address].startswith('BootServices.') or services[address].startswith('Console')):
            request['implemented']='Stopped forbidden post-exit boot-service or console use'
            stop_reason_override='Guest used boot services after ExitBootServices'
            u.emu_stop();return
        if services[address]=='BootServices.ExitBootServices' and options.exit_boot_services:
            image_handle,map_key=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1]]
            request.update(map_key=map_key,current_map_key=map_state.key)
            status=map_library.exit_map(ctypes.byref(map_state),map_key) if image_handle==handle else 0x80000002
            if status==0:
                firmware_exited=True
                for offset in [32,36,40,44,48,52,60]:put(system+offset,0)
                header(system,0x5453595320494249,72)
            request.update(implemented='Compiled C map-key validation; no registered events or active watchdog; disable boot/console interfaces and retain runtime mappings',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return""")
s=s.replace("device_checkpoints=[]", """if options.exit_boot_services:
    import pefile
    from armv7_mmu import debug_read,debug_translate
    kernel_pe=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'))
    kernel_entry_rva=kernel_pe.OPTIONAL_HEADER.AddressOfEntryPoint
    def kernel_entry_hook(uc,address,size,data):
        global kernel_entry,stop_reason_override
        if not firmware_exited or address&4095!=(kernel_entry_rva&~1)&4095:return
        candidate=address-(kernel_entry_rva&~1)
        if candidate&4095:return
        try:
            head=debug_read(u,candidate,4096)
            if head[:2]!=b'MZ':return
            pe_offset=struct.unpack_from('<I',head,60)[0]
            if pe_offset+96>len(head) or head[pe_offset:pe_offset+4]!=b'PE\\0\\0':return
            entry_rva=struct.unpack_from('<I',head,pe_offset+40)[0]
            image_size=struct.unpack_from('<I',head,pe_offset+80)[0]
            if entry_rva!=kernel_entry_rva or image_size!=kernel_pe.OPTIONAL_HEADER.SizeOfImage:return
            instruction=debug_read(u,address,4)
            if instruction!=kernel_pe.get_data(kernel_entry_rva&~1,4):return
            kernel_entry=dict(virtual_pc=hex(address),physical_pc=hex(debug_translate(u,address)),image_base=hex(candidate),entry_rva=hex(entry_rva),image_size=image_size,instruction_bytes=instruction.hex(),loader_block_r0=hex(u.reg_read(UC_ARM_REG_R0)))
            stop_reason_override='NT kernel entry reached (stopped before first instruction)'
            u.emu_stop()
        except (ValueError,UcError,struct.error):return
    u.hook_add(UC_HOOK_BLOCK,kernel_entry_hook,begin=0x80000000,end=0xffffffff)
device_checkpoints=[]""")
s=s.replace("out['whole_donor_disk']=", "out['kernel_reached']=kernel_entry is not None\nout['kernel_entry']=kernel_entry\nout['firmware_exited']=firmware_exited\nout['whole_donor_disk']=")
s=s.replace("if options.whole_donor_disk and", "if options.exit_boot_services and not (options.phone_derived_map and options.firmware_mmu):parser.error('--exit-boot-services requires modeled memory and MMU')\nif options.whole_donor_disk and")
p.write_text(s)
