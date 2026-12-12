from pathlib import Path
import sys,runpy,contextlib,io,json
sys.argv=['probe','--no-report','--phone-derived-map','--firmware-mmu','--ram-uncached','--instruction-budget','1']
with contextlib.redirect_stdout(io.StringIO()):c=runpy.run_path('work/probe_efi_entry.py')
s=c['map_state']
for i in range(s.count):
 d=s.descriptors[i]
 if 1<=d.type<=7:assert d.attributes&9==9
p=Path('outputs/verification/mmu-cache-capabilities.json')
p.write_text(json.dumps(dict(passed=True,modeled_usable_ram_supports_UC_and_WB=True,current_firmware_mapping='Normal WBWA; capabilities describe supported configurations',scope='Emulator only; physical Lumia cache support not measured'),indent=2))
print(p.read_text())
