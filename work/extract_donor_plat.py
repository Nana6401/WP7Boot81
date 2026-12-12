from pathlib import Path
with open('work/python/lumia520.img','rb') as f:
 f.seek(54525952);b=f.read(8388608)
assert len(b)==8388608;Path('work/lumia520-partitions/19.PLAT.img').write_bytes(b)
