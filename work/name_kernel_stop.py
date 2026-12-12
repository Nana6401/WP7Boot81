from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps');import pefile
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-driver-probe.json').read_text());base=int(p['kernel_entry']['image_base'],16);pe=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/ntoskrnl.exe')
exports=sorted((e.address,e.name.decode(errors='replace') if e.name else str(e.ordinal)) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols)
for target in [0x2151c,0x169ce0,0x17f8ee]:
 lower=[(a,n) for a,n in exports if a<=target];print(hex(target),'nearest',[(hex(a),n,hex(target-a)) for a,n in lower[-3:]])
print('bytes',pe.get_data(0x2151c,4).hex())
