"""Build a clearly labeled emulation map from captured phone banks and OSBL-derived exclusions."""
from pathlib import Path
import json,csv
root=Path(__file__).resolve().parents[1]
live=json.loads((root/'outputs/bootloader/live-capture/physical-ram-banks.json').read_text())
derived=json.loads((root/'outputs/bootloader/analysis/derived-osbl-ram-table.json').read_text())
candidate=[(int(r['start'],16),int(r['start'],16)+r['bytes']) for r in derived['regions']
           if r['attribute']==1 and r['domain']==1 and r['type']==5 and r['category']!=5]
# Priority overlays are deliberately local to the probe's known layout.
overlays=[(0x03900000,0x03b00000,0,'Existing CE apps-loader RAM reservation'),
          (0x01000000,0x010ec000,1,'Probe donor boot manager image'),
          (0x03000000,0x03200000,4,'Probe firmware tables, heap and stack')]
descriptors=[]
for bank in live['banks']:
    start=int(bank['start'],16);end=start+bank['bytes']
    points={start,end}
    for a,b in candidate+[(a,b) for a,b,_,_ in overlays]:
        if start<a<end:points.add(a)
        if start<b<end:points.add(b)
    points=sorted(points)
    for a,b in zip(points,points[1:]):
        kind=7 if any(c<=a and b<=d for c,d in candidate) else 0
        reason='OSBL-derived application RAM (emulation assumption)' if kind==7 else 'Reserved by default / OSBL exclusions'
        for c,d,t,name in overlays:
            if c<=a and b<=d:kind=t;reason=name
        descriptors.append(dict(type=kind,physical_start=a,virtual_start=0,pages=(b-a)//4096,
                                attributes=8,reason=reason))
report=dict(kind='Phone-derived emulation prototype, NOT approved physical allocation plan',
            measured_banks=live['banks'],ownership_source='Original OSBL constructor executed with live bank inputs',
            modeled_efi_layout=True,hardware_allocation_approved=False,descriptors=descriptors)
path=root/'outputs/bootloader/analysis/phone-derived-efi-map.json'
path.write_text(json.dumps(report,indent=2))
with path.with_suffix('.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['start','end_exclusive','MiB','EFI_type','reason'])
    for d in descriptors:writer.writerow([hex(d['physical_start']),hex(d['physical_start']+d['pages']*4096),d['pages']/256,d['type'],d['reason']])
assert sum(d['pages']*4096 for d in descriptors)==live['total_ram_bytes']
assert all(d['pages']>0 and not d['physical_start']%4096 for d in descriptors)
print(f'Built {len(descriptors)} prototype EFI descriptors over {live["total_ram_bytes"]//(1024*1024)} MiB captured DDR.')
