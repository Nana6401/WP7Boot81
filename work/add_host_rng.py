from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('datetime,re,collections','datetime,re,collections,secrets')
s=s.replace("parser.add_argument('--trace-mobile'","parser.add_argument('--host-rng',action='store_true',help='Expose a host OS randomness backend for offline emulation only')\nparser.add_argument('--trace-mobile'")
s=s.replace('heap_next=ram+0x20000', '''if options.host_rng:
    rng_protocol=ram+0x8800;rng_handle=ram+0x8900
    host_rng_algorithm=uuid.uuid5(uuid.NAMESPACE_URL,'urn:wpboot:offline:host-os-randomness').bytes_le
    put(rng_protocol,trap('RNG.GetInfo'));put(rng_protocol+4,trap('RNG.GetRNG'))
    protocol_registry[(rng_handle,'3152bca5-eade-433d-862e-c01cdc291f44')]=rng_protocol
heap_next=ram+0x20000''')
s=s.replace("        if services[address].startswith('BlockIO.')", """        if services[address].startswith('RNG.') and options.host_rng:
            this,a,b,c=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]]
            status=0x80000002
            if this==rng_protocol:
                if services[address]=='RNG.GetInfo' and a:
                    capacity=struct.unpack('<I',u.mem_read(a,4))[0]
                    put(a,16)
                    if capacity<16:status=0x80000005
                    elif b:u.mem_write(b,host_rng_algorithm);status=0
                elif services[address]=='RNG.GetRNG' and b and c:
                    if a and bytes(u.mem_read(a,16))!=host_rng_algorithm:status=0x80000003
                    elif b>0x100000:status=0x80000009
                    else:u.mem_write(c,secrets.token_bytes(b));status=0
                    request['byte_count']=b
            request.update(implemented='Host OS cryptographic randomness for offline emulation; no Lumia RNG claim',status=hex(status))
            u.reg_write(UC_ARM_REG_R0,status);u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR));return
        if services[address].startswith('BlockIO.')""")
s=s.replace("out['donor_storage_device_path']=", "out['host_rng']=options.host_rng\nout['donor_storage_device_path']=")
s=s.replace("name='efi-donor-storage-probe.json'", "name='efi-host-rng-probe.json' if options.host_rng else 'efi-donor-storage-probe.json'")
p.write_text(s)
