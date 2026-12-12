import json,sys,collections
from pathlib import Path
d=json.loads((Path('outputs/bootloader/analysis')/sys.argv[1]).read_text());a=d['kernel_wait_audit']
print('Checkpoint',a['checkpoint'],'current',a['current_thread'],'read bytes',a['read_bytes'])
for p in a['processes']:
 print('PROCESS',p['pid'],p['image'],'threads',p['active_threads'])
 for t in p['threads']:
  print('THREAD',t['address'],'state',t['state'],'wait',t['wait_reason'],'object',t.get('wait_object',t.get('wait_object_error')),'start',t['start'])
  names=[]
  for f in t['frames'][:12]:
   c=f['code'];names.append((c.get('nearest_public',c['module']+'+'+c['rva']) if c else f['return_address']))
  print('  '+' -> '.join(names))
