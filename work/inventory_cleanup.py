from pathlib import Path
import os,heapq,shutil
root=Path.cwd();rows=[];totals={}
for parent,dirs,files in os.walk(root/'work'):
 for name in files:
  p=Path(parent)/name
  try:n=p.stat().st_size
  except OSError:continue
  part=p.relative_to(root/'work').parts[0];totals[part]=totals.get(part,0)+n
  if n>50*1024*1024:rows.append((n,str(p)))
print('FREE_GIB',round(shutil.disk_usage(root).free/2**30,2))
for n,p in sorted(rows,reverse=True)[:20]:print(round(n/2**30,3),'GiB',p)
print('WORK_DIR_TOTALS',[(p,round(n/2**30,3)) for p,n in sorted(totals.items(),key=lambda x:x[1],reverse=True)[:12]])
