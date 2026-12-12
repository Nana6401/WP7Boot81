from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();s='\n'.join(line for line in s.split('\n') if 'mapped_hal=(struct.unpack' not in line or '-(hal_init&~1)' in line);p.write_text(s)
p=Path('work/test_local_tlbi_translation.py');s=p.read_text().replace("for kind in ['none','native','cpr']:","for kind in ['none','native','cpr','adapter']:")
s=s.replace("mcr=bytes([0x08,0xee,0x17+0x20*op,0x3f]) if kind=='native' else bytes.fromhex('00bf00bf')", "mcr=bytes([0x08,0xee,(0x17 if kind=='native' else 0x13)+0x20*op,0x3f]) if kind in ['native','adapter'] else bytes.fromhex('00bf00bf')")
s=s.replace("u.hook_add(UC_HOOK_CODE,remap,begin=0x100002,end=0x100002);u.emu_start", "u.hook_add(UC_HOOK_CODE,remap,begin=0x100002,end=0x100002)\n  if kind=='adapter':\n   from local_tlbi_adapter import install_sites\n   records=[];install_sites(u,0x100000,[dict(rva=2,original=mcr.hex(),opcode2=op,rt=3)],lambda uc,a,n:bytes(uc.mem_read(a,n)),records)\n  u.emu_start")
p.write_text(s)
