from pathlib import Path
import sys,runpy,contextlib,io,json,ctypes
sys.argv=['probe','--no-report','--phone-derived-map','--firmware-mmu','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):c=runpy.run_path('work/probe_efi_entry.py')
s=c['map_state'];setup=c['mmu_setup'];first=setup['table_base'];last=first+setup['storage_bytes']
entries=[s.descriptors[i] for i in range(s.count)]
owner=[d for d in entries if d.physical_start<=first and d.physical_start+d.pages*4096>=last]
assert len(owner)==1 and owner[0].type==4
assert all(not(d.type==7 and d.physical_start<last and d.physical_start+d.pages*4096>first) for d in entries)
assert c['u'].cpr_read(15,0,2,0,0,0,False)==first
assert c['u'].cpr_read(15,0,1,0,0,0,False)&1
report=dict(passed=True,table_storage_reserved_from_allocator=True,initial_MMU_enabled=True,TTBR0_matches_reserved_table=True,reservation_base=hex(first),reservation_bytes=setup['storage_bytes'],scope='Offline C ownership map and Unicorn CPU')
Path('outputs/verification/mmu-reservation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
