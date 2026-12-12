from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('ctypes,time,datetime','ctypes,time,datetime,re')
s=s.replace("and '0xc0000225' in ''.join(console_output)","and re.search(r'Status: (0x[0-9a-fA-F]+)', ''.join(console_output))")
s=s.replace("stop_reason_override='Boot Manager error 0xc0000225 waiting for input'","stop_reason_override='Boot Manager error '+re.search(r'Status: (0x[0-9a-fA-F]+)', ''.join(console_output)).group(1)+' waiting for input'")
s=s.replace("heap_next=ram+0x20000", """if options.donor_storage:
    block_io=ram+0x8600;block_media=ram+0x8700
    storage_file=(root/'work/lumia520-partitions/20.EFIESP.fat').open('rb')
    storage_size=storage_file.seek(0,2);storage_file.seek(0)
    assert storage_size==(end-start+1)*512
    u.mem_write(block_io,struct.pack('<Q',0x10000))
    put(block_io+8,block_media)
    for offset,method in [(12,'Reset'),(16,'ReadBlocks'),(20,'WriteBlocks'),(24,'FlushBlocks')]:
        put(block_io+offset,trap('BlockIO.'+method))
    media=bytearray(32)
    struct.pack_into('<I5B',media,0,1,0,1,1,1,0)
    struct.pack_into('<II',media,12,512,1)
    struct.pack_into('<Q',media,24,storage_size//512-1)
    u.mem_write(block_media,bytes(media))
    protocol_registry[(device_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=block_io
heap_next=ram+0x20000""")
s=s.replace("        if services[address]=='RuntimeServices.GetVariable'", """        if services[address].startswith('BlockIO.') and options.donor_storage:
            method=services[address].split('.')[-1]
            this,media_id,lo,hi=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if this==block_io:
                if method in ('Reset','FlushBlocks'):status=0
                else:
                    count,buffer=struct.unpack('<II',u.mem_read(u.reg_read(UC_ARM_REG_SP),8))
                    lba=lo|(hi<<32);request.update(lba=lba,byte_count=count)
                    if media_id!=1:status=0x8000000d
                    elif count%512:status=0x80000004
                    elif count>0x1000000 or lba*512+count>storage_size or (count and not buffer):status=0x80000002
                    elif method=='WriteBlocks':status=0x80000008
                    else:
                        storage_file.seek(lba*512);payload=storage_file.read(count)
                        if len(payload)!=count:raise RuntimeError('Short donor image read')
                        if count:u.mem_write(buffer,payload)
                        status=0
            request['implemented']='Read-only donor EFIESP image backend; no physical device access'
            request['status']=hex(status)
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='RuntimeServices.GetVariable'""")
needle="            request['protocol_guid']=guid\n            if args[0]==handle"
s=s.replace(needle,"""            request['protocol_guid']=guid
            if options.donor_storage and (args[0],guid) in protocol_registry and args[2]:
                put(args[2],protocol_registry[(args[0],guid)])
                request['implemented']='Explicit offline protocol registry'
                request['status']='0x0'
                u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
            if args[0]==handle""")
p.write_text(s)
