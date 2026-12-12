from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("parser.add_argument('--donor-disk'", "parser.add_argument('--whole-donor-disk',action='store_true',help='Expose read-only parent donor disk and parented partition paths')\nparser.add_argument('--donor-disk'")
s=s.replace("nvram_file=root/", "if options.whole_donor_disk and not (options.donor_disk and options.donor_storage):parser.error('--whole-donor-disk requires --donor-storage --donor-disk')\nnvram_file=root/")
s=s.replace("if options.donor_storage:\n    # UEFI packed", "storage_parent_path=b''\nif options.whole_donor_disk:\n    storage_parent_path=struct.pack('<BBH',1,4,20)+uuid.uuid5(uuid.NAMESPACE_URL,'urn:wpboot:offline:donor-disk-controller').bytes_le\nif options.donor_storage:\n    # UEFI packed")
s=s.replace("u.mem_write(device_root_path,struct.pack('<BBHIQQ'", "u.mem_write(device_root_path,storage_parent_path+struct.pack('<BBHIQQ'")
s=s.replace("            slot=ram+0x9000+index*128\n            part_handle=slot;part_path=slot+4;part_io=slot+56;part_media=slot+88", "            slot=ram+0x9000+index*256\n            part_handle=slot;part_path=slot+4;part_io=slot+80;part_media=slot+112")
s=s.replace("u.mem_write(part_path,struct.pack('<BBHIQQ'", "u.mem_write(part_path,storage_parent_path+struct.pack('<BBHIQQ'")
needle="            block_devices[part_io]=(donor_file,first*512,(last-first+1)*512)"
s=s.replace(needle,needle+'''
        if options.whole_donor_disk:
            whole_io=ram+0x8a00;whole_media=ram+0x8a40;whole_handle=ram+0x8b00;whole_path=ram+0x8b10
            u.mem_write(whole_path,storage_parent_path+b'\\x7f\\xff\\x04\\0')
            u.mem_write(whole_io,bytes(u.mem_read(block_io,32)));put(whole_io+8,whole_media)
            u.mem_write(whole_media,bytes(u.mem_read(block_media,32)))
            u.mem_write(whole_media+6,b'\\0') # LogicalPartition = FALSE
            u.mem_write(whole_media+24,struct.pack('<Q',disk.stat().st_size//512-1))
            protocol_registry[(whole_handle,'09576e91-6d3f-11d2-8e39-00a0c969723b')]=whole_path
            protocol_registry[(whole_handle,'964e5b21-6459-11d2-8e39-00a0c969723b')]=whole_io
            block_devices[whole_io]=(donor_file,0,disk.stat().st_size)
''')
s=s.replace("out['device_checkpoints']=", "out['whole_donor_disk']=options.whole_donor_disk\nout['device_checkpoints']=")
s=s.replace("Read-only donor EFIESP image backend; no physical device access", "Read-only donor image block backend; no physical device access")
p.write_text(s)
