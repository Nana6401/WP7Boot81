from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('collections,secrets','collections,secrets,hashlib',1)
s=s.replace("parser.add_argument('--phone-derived-map'", "parser.add_argument('--direct-ffu',action='store_true',help='Read donor disk directly from verified retained FFU without a materialized disk image')\nparser.add_argument('--phone-derived-map'",1)
s=s.replace("    disk=root/'work/python/lumia520.img'", "    if options.direct_ffu:\n        from ffu_disk import FfuDisk\n        manifest=json.loads((root/'outputs/firmware-backups/manifest.json').read_text())\n        source_entry=next(x for x in manifest if x['Backup'].lower().endswith('.ffu'))\n        source_path=root/'outputs/firmware-backups'/Path(source_entry['Backup']).name\n        digest=hashlib.sha256()\n        with source_path.open('rb') as verified_source:\n            for block in iter(lambda:verified_source.read(8*1024*1024),b''):digest.update(block)\n        assert digest.hexdigest().lower()==source_entry['SHA256'].lower(),'Donor FFU backup hash mismatch'\n        disk=FfuDisk(source_path);disk.info['source_sha256']=digest.hexdigest()\n    else:disk=root/'work/python/lumia520.img'",1)
s=s.replace("out['donor_disk_partitions']=options.donor_disk", "out['donor_disk_backend']=disk.info if options.donor_storage and options.direct_ffu else dict(type='materialized disk image')\nout['donor_disk_partitions']=options.donor_disk",1);p.write_text(s)
p=Path('work/demand_ram.py');p.write_text('''"""Demand backing in bounded chunks of advertised ordinary RAM; never fabricate MMIO/fetch pages."""
from unicorn import UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED
class DemandRam:
 def __init__(self,ranges,max_bytes=512*1024*1024):
  self.ranges=tuple((start,start+length) for start,length in ranges);self.max_bytes=max_bytes;self.pages=set();self.mapping_calls=0
 def try_back(self,u,access,address,size):
  if access not in [UC_MEM_READ_UNMAPPED,UC_MEM_WRITE_UNMAPPED] or size<=0:return False
  first=address&~4095;last=(address+size+4095)&~4095
  region=next(((a,b) for a,b in self.ranges if a<=first and last<=b),None)
  if region is None:return False
  a,b=region;start=max(a,first&~0x1fffff);end=min(b,(first&~0x1fffff)+0x200000)
  for lo,hi,protection in u.mem_regions():
   if lo<=first<=hi:return False
   if hi<first:start=max(start,hi+1)
   elif lo>first:end=min(end,lo)
  if start>=end or (len(self.pages)*4096+end-start)>self.max_bytes:return False
  u.mem_map(start,end-start);self.pages.update(range(start,end,4096));self.mapping_calls+=1
  return True
''')
