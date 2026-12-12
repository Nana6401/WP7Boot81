from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--emulated-nvram'","parser.add_argument('--donor-disk',action='store_true',help='Expose donor GPT partitions as read-only emulated block devices')\nparser.add_argument('--emulated-nvram'")
s=s.replace('if options.donor_storage:\n    block_io=', 'block_devices={}\nif options.donor_storage:\n    block_io=')
s=s.replace("    protocol_registry[(device_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=block_io", """    protocol_registry[(device_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=block_io
    block_devices[block_io]=(storage_file,0,storage_size)
    if options.donor_disk:
        donor_file=disk.open('rb')
        partition_count=struct.unpack_from('<I',gpt,80)[0]
        assert partition_count<=128 and 128<=entry_size<=4096
        for index in range(partition_count):
            if index==20:continue
            donor_file.seek(table_lba*512+index*entry_size);part=donor_file.read(entry_size)
            if part[:16]==bytes(16):continue
            first,last=struct.unpack_from('<QQ',part,32)
            assert first<=last and (last+1)*512<=disk.stat().st_size
            slot=ram+0x9000+index*128
            part_handle=slot;part_path=slot+4;part_io=slot+56;part_media=slot+88
            u.mem_write(part_path,struct.pack('<BBHIQQ',4,1,42,index+1,first,last-first+1)+part[16:32]+bytes([2,2])+b'\\x7f\\xff\\x04\\0')
            u.mem_write(part_io,bytes(u.mem_read(block_io,32)));put(part_io+8,part_media)
            u.mem_write(part_media,bytes(u.mem_read(block_media,32)));u.mem_write(part_media+24,struct.pack('<Q',last-first))
            protocol_registry[(part_handle,'09576e91-6d3f-11d2-8e39-00a0c969723b')]=part_path
            protocol_registry[(part_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=part_io
            block_devices[part_io]=(donor_file,first*512,(last-first+1)*512)
""")
s=s.replace("            if this==block_io:", "            if this in block_devices:\n                backing,backing_offset,backing_size=block_devices[this]")
s=s.replace('lba*512+count>storage_size','lba*512+count>backing_size').replace('storage_file.seek(lba*512);payload=storage_file.read(count)','backing.seek(backing_offset+lba*512);payload=backing.read(count)')
s=s.replace("request.update(lba=lba,byte_count=count)","request.update(lba=lba,byte_count=count,backing_byte_offset=backing_offset)")
s=s.replace("        if services[address]=='BootServices.LocateProtocol'", """        if services[address]=='BootServices.ConnectController' and options.donor_storage:
            request.update(implemented='No driver-binding instances installed in this emulator',status='0x8000000e')
            u.reg_write(UC_ARM_REG_R0,0x8000000e);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address]=='BootServices.LocateProtocol'""")
s=s.replace("out['emulated_nvram']=", "out['donor_disk_partitions']=options.donor_disk\nout['emulated_nvram']=")
s=s.replace("name='efi-nvram-probe.json'", "name='efi-donor-disk-probe.json' if options.donor_disk else 'efi-nvram-probe.json'")
p.write_text(s)
