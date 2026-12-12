"""Read-only bounded walk of the held donor's 32-bit loaded-module list."""
import json,struct,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
guard=json.loads((root/'outputs/verification/current-storage-guard.json').read_text());control=Path(guard['live_control_directory'])
status=json.loads((control/'status.json').read_text())
if status['state']!='idle':raise SystemExit('Module lookup requires an idle held CPU')
report=root/'outputs/bootloader/analysis'/status['last_report'];d=json.loads(report.read_text())
base=int(d['kernel_entry']['image_base'],16)
symbols=json.loads((root/'outputs/driver-port/cpu-experiments/ntos-public-symbols.json').read_text())
head=base+next(s['rva'] for s in symbols if s['name']=='PsLoadedModuleList')
target=root/'outputs/verification'/f"loaded-modules-{status['estimated_kernel_instructions']}.json"
if target.exists():raise SystemExit('Refusing to overwrite module evidence')
def peek(address,size=8):
 raw=subprocess.run([sys.executable,str(root/'work/live_probe_command.py'),'inspect','--address',hex(address),'--size',str(size),'--wait','5'],cwd=root,capture_output=True,text=True,check=True)
 r=json.loads(raw.stdout)
 if not r.get('ok') or r['result'].get('preview_bytes')!=size:raise ValueError('Unreadable bounded module field '+hex(address))
 return bytes.fromhex(r['result']['preview_hex'])
def text(address,length):
 if not 0<=length<=256 or length&1:raise ValueError('Invalid module name length')
 data=bytearray()
 while length:
  size=next(n for n in [8,4,2,1] if n<=length and n<=4096-(address&4095))
  data.extend(peek(address,size));address+=size;length-=size
 return data.decode('utf-16-le',errors='replace')
current=struct.unpack('<I',peek(head,4))[0];seen=set();modules=[]
while current!=head and len(modules)<128:
 if current in seen or current&3:raise ValueError('Invalid/cyclic loaded module list')
 seen.add(current);next_entry=struct.unpack('<I',peek(current,4))[0]
 image,entry=struct.unpack('<II',peek(current+0x18))
 image_size=struct.unpack('<I',peek(current+0x20,4))[0]
 length,maximum,buffer=struct.unpack('<HHI',peek(current+0x2c))
 if length>maximum or image_size>0x10000000:raise ValueError('Invalid loaded module record')
 modules.append(dict(name=text(buffer,length),base=hex(image),entry=hex(entry),size=image_size,list_entry=hex(current)))
 current=next_entry
if json.loads((control/'status.json').read_text())!=status:raise ValueError('CPU moved during module walk')
if not any(int(m['base'],16)==base and m['size']==d['kernel_entry']['image_size'] for m in modules):raise ValueError('Kernel record failed module-layout validation')
proof=dict(instructions=status['estimated_kernel_instructions'],modules=modules,list_complete=current==head,source_report=str(report),report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),scope='Loaded images only; list membership is not proof of successful driver initialization')
target.write_text(json.dumps(proof,indent=2));print('Saved',target)
for m in modules:print(m['base'],hex(m['size']),m['name'])
