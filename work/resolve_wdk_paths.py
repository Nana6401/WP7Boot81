import json
from pathlib import Path
t=json.loads(Path('work/wdk8-msi-tables.json').read_text());dirs={a:(b,c) for a,b,c in t['directories']};components=dict(t['components'])
def path(d):
 if not d or d=='TARGETDIR':return ''
 parent,name=dirs[d];name=name.split(':')[0].split('|')[-1]
 return path(parent)+('/'+name if name!='.' else '')
for f in t['files']:
 if f[2].split('|')[-1] in ['ntddk.h','wdm.h','ntoskrnl.lib','hal.lib']:
  print(path(components[f[1]])+'/'+f[2].split('|')[-1], f[0], next(m[2] for m in t['media'] if int(f[4])<=int(m[1])))
