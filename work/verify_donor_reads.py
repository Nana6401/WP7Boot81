from pathlib import Path
import json,hashlib,collections
r=Path('outputs/bootloader/analysis/efi-donor-storage-probe.json');p=json.loads(r.read_text())
fat=Path('work/lumia520-partitions/20.EFIESP.fat').read_bytes()
checks=[]
for suffix in ['EFI/Microsoft/Boot/BCD','Windows/System32/Boot/mobilestartup.efi']:
 f=Path('outputs/extracted/lumia520-efiesp')/suffix
 data=f.read_bytes();offset=fat.find(data)
 assert offset>=0 and fat.find(data,offset+1)<0
 reads=[(x['lba']*512,x['lba']*512+x['byte_count']) for x in p['requests'] if x['service']=='BlockIO.ReadBlocks' and x.get('status')=='0x0']
 covered=offset
 for a,b in sorted(reads):
  if a<=covered:covered=max(covered,b)
 assert covered>=offset+len(data),(suffix,offset,covered)
 checks.append(dict(file=suffix,bytes=len(data),partition_byte_offset=offset,sha256=hashlib.sha256(data).hexdigest(),complete_file_covered_by_successful_reads=True))
assert not p['faults']
assert p['requests'][-1]['service']=='RuntimeServices.ResetSystem'
assert all(x['status']=='0x80000008' for x in p['requests'] if x['service']=='BlockIO.WriteBlocks')
report=dict(passed=True,files=checks,mapped_image=p['mapped_pe_images'],final_service=p['requests'][-1],services=dict(collections.Counter(x['service'] for x in p['requests'])),kernel_reached=False,limitation='Reset requested by donor mobilestartup; cause not established. Physical firmware unchanged.')
Path('outputs/verification/donor-storage.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
