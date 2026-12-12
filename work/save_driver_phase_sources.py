from pathlib import Path
import json,hashlib
root=Path.cwd();folder=root/'outputs/bootloader/emulator';manifest=[]
for name in ['probe_efi_entry.py','armv7_mmu.py','arm32_runtime_map.py']:
 source=root/'work'/name;target=folder/name;target.write_bytes(source.read_bytes());manifest.append(dict(file=name,sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
(folder/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
p=root/'outputs/driver-port/PORTING-ROUTE.md';s=p.read_text().replace('Their source license is preserved.','Their source license is preserved. The inspected lk_umia revision is 5ff7dd8d41c38515feb20e2be99d842711d175ef.');p.write_text(s)
