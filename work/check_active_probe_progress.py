from pathlib import Path
import json,re
s=json.loads(Path('outputs/verification/current-storage-guard.json').read_text());p=Path(s['session_directory'])/'probe.stdout.log'
if p.exists():
 with p.open('rb') as f:f.seek(max(0,p.stat().st_size-32768));b=f.read()
 lines=re.findall(rb'KERNEL_PROGRESS [^\r\n]*',b);print('Log bytes:',p.stat().st_size);print(*(x.decode(errors='replace') for x in lines[-2:]),sep='\n')
 for prefix in [b'KERNEL_EXCEPTION_DIAGNOSTIC',b'KERNEL_FAULT_RETRY']:
  for raw in re.findall(prefix+rb' ([^\r\n]*)',b)[-2:]:
   event=json.loads(raw);mapping=event.get('mapping',{});access=event.get('access') or {};retry=event.get('native_retry',{})
   print(prefix.decode(),dict(pc=event.get('pc',event.get('fault_pc')),address=access.get('address'),write=access.get('write'),mapping_kind=mapping.get('kind'),first=mapping.get('first_descriptor'),second=mapping.get('second_descriptor'),retry_completed=retry.get('completed'),retry_value=retry.get('value_hex')))
