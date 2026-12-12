import sys,json,hashlib
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from checkpoint_codec import load_checkpoint
latest=json.loads(Path('outputs/checkpoints/latest.json').read_text());g=load_checkpoint(latest['path']);h=g['cold_smem'];start,size=h.allocations[107]
assert latest['count']>3742328018 and not g['kernel_debug_events'] and size==128 and h.word(start+0x20)==0x20000 and h.record['peer_present'] is False
r=dict(passed=True,checkpoint=latest,count=latest['count'],guest_debug_events=[],smd_item=107,allocation_offset=start,size=size,guest_local_version=h.word(start+0x20),peer_present=False,other_version_words=[h.word(start+4*i) for i in range(32) if i!=8],qcsmd_sha256=hashlib.sha256(Path('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/qcsmd8930.sys').read_bytes()).hexdigest(),scope='Read-only restored-state proof; SMD fatal boundary passed, no guest execution or peer replies fabricated')
Path('outputs/verification/smd-replay-resolution-4b-20261210.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='other_version_words'},indent=2))
