from pathlib import Path
import json,hashlib,struct
root=Path(__file__).resolve().parents[1]
device=root/'outputs/device-backup/lumia800-full-disk.img'
checks=[]
def digest(data):return hashlib.sha256(data).hexdigest()
with device.open('rb') as file:
    for offset,size,name in [(512,512000,'partition-1.bin'),(512512,1536000,'partition-2-osbl.bin')]:
        file.seek(offset);data=file.read(size)
        extracted=(root/'outputs/bootloader/original-partitions'/name).read_bytes()
        checks.append(dict(kind='partition_bytes',name=name,passed=data==extracted,sha256=digest(data)))
    file.seek(2048512);fat=file.read(153600000)
    checks.append(dict(kind='FAT_partition',passed=digest(fat)==digest((root/'work/device-partitions/2.fat').read_bytes())))
    file.seek(155651072);pmm=file.read(65536)
    checks.append(dict(kind='PMM_partition',passed=pmm==(root/'outputs/device-backup/pmm-original.bin').read_bytes()))
sector=struct.unpack_from('<H',fat,11)[0];sectors_per_cluster=fat[13]
reserved=struct.unpack_from('<H',fat,14)[0];fat_count=fat[16]
root_entries=struct.unpack_from('<H',fat,17)[0]
total_sectors=struct.unpack_from('<H',fat,19)[0] or struct.unpack_from('<I',fat,32)[0]
fat_sectors=struct.unpack_from('<H',fat,22)[0]
assert sector==512 and sectors_per_cluster and fat_sectors and fat[510:512]==b'\x55\xaa'
root_sectors=(root_entries*32+sector-1)//sector
first_data=reserved+fat_count*fat_sectors+root_sectors
cluster_count=(total_sectors-first_data)//sectors_per_cluster
assert 4085<=cluster_count<65525,'Expected the actual FAT16 volume'
cluster_bytes=sector*sectors_per_cluster
def chain(first,wanted=None):
    data=bytearray();seen=set();cluster=first
    while cluster<0xfff8:
        if cluster<2 or cluster>=0xfff0 or cluster in seen:raise ValueError('Invalid/cyclic FAT chain')
        seen.add(cluster)
        offset=(first_data+(cluster-2)*sectors_per_cluster)*sector
        if offset+cluster_bytes>len(fat):raise ValueError('File data extends outside backed-up partition')
        data.extend(fat[offset:offset+cluster_bytes])
        if wanted is not None and len(data)>=wanted:return bytes(data[:wanted])
        cluster=struct.unpack_from('<H',fat,reserved*sector+cluster*2)[0]
    if wanted is not None and len(data)<wanted:raise ValueError('Truncated FAT chain')
    return bytes(data if wanted is None else data[:wanted])
def entries(directory):
    result={}
    for offset in range(0,len(directory),32):
        entry=directory[offset:offset+32]
        if not entry or entry[0]==0:break
        if entry[0]==0xe5 or entry[11]==15:continue
        base=entry[:8].decode('ascii',errors='replace').rstrip()
        extension=entry[8:11].decode('ascii',errors='replace').rstrip()
        name=base+('.'+extension if extension else '')
        result[name.lower()]=dict(cluster=struct.unpack_from('<H',entry,26)[0],
                                  bytes=struct.unpack_from('<I',entry,28)[0],attributes=entry[11])
    return result
root_offset=(reserved+fat_count*fat_sectors)*sector
root_dir=entries(fat[root_offset:root_offset+root_entries*32])
assert root_dir['image3']['attributes']&16
image_dir=entries(chain(root_dir['image3']['cluster']))
for name in ['emmcboot.mbn','amss.mbn','adsp.mbn']:
    entry=image_dir[name];actual=chain(entry['cluster'],entry['bytes'])
    expected=(root/'outputs/device-backup/image3'/name).read_bytes()
    checks.append(dict(kind='independent_FAT16_member',name=name,passed=actual==expected,sha256=digest(actual)))
report=dict(passed=all(c['passed'] for c in checks),checks=checks,
            fat_geometry=dict(partition_bytes=len(fat),header_advertised_bytes=total_sectors*sector,
                              geometry_mismatch=total_sectors*sector>len(fat),
                              verified_file_clusters_within_partition=True),
            scope='Verifies backed-up boot files and PMM against the verified full disk image; no phone write')
(root/'outputs/verification/image-provenance.json').write_text(json.dumps(report,indent=2))
print(f'Image provenance: {sum(c["passed"] for c in checks)}/{len(checks)} checks passed.')
if not report['passed']:raise SystemExit(1)
