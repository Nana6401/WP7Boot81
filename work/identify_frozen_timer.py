from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
r=json.load(open('outputs/bootloader/analysis/efi-timer-backend-trace.json'));t=r['hal_timer_trace'][0];needle=bytes.fromhex(t['callback_code'])[:32]
for path in Path('outputs/extracted/lumia520-mainos/Windows/System32').glob('*Timers*.dll'):
 p=pefile.PE(str(path));b=p.get_memory_mapped_image();at=b.find(needle)
 print(path.name,'match',hex(at), 'preferred',hex(p.OPTIONAL_HEADER.ImageBase),'size',hex(p.OPTIONAL_HEADER.SizeOfImage))
 if at>=0:
  print('module loaded base',hex((int(t['callback'],16)&~1)-at));print('globalptrliteral_rva',hex(at+0x50))
  Path('outputs/driver-port/cpu-experiments/frozen-timer-identity.json').write_text(json.dumps(dict(file=str(path),rva=hex(at),loaded_base=hex((int(t['callback'],16)&~1)-at),frequency=6750000,raw_constant='0x19535c22',scope='Recovered from actual callback bytes/descriptor; frozen raw value is nonzero, elapsed remains zero'),indent=2))
