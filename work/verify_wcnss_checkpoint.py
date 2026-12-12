"""Read-only evidence of guest-loaded WCNSS segment bytes in a saved CPU."""
import sys,json,hashlib,struct,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
from control_files import read_json,atomic_json
from checkpoint_codec import load_checkpoint,architectural_state,device_fingerprints
from wcnss_reserved_ram import IMAGE,SHA,ranges

parser=argparse.ArgumentParser();parser.add_argument('--minimum-count',type=int,default=5000000000);args=parser.parse_args()
latest=read_json(ROOT/'outputs/checkpoints/latest.json')
if latest['count']<args.minimum_count:raise ValueError('Requested checkpoint count not yet available')
g=load_checkpoint(latest['path']);u=g['u'];data=IMAGE.read_bytes();ranges(data)
before=(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
h=struct.unpack_from('<16sHHIIIIIHHHHHH',data);segments=[]
for i in range(h[10]):
 kind,off,va,pa,filesz,memsz,flags,align=struct.unpack_from('<8I',data,h[5]+i*h[9])
 if kind!=1 or (flags>>24)&7==2 or not filesz:continue
 actual=bytes(u.mem_read(pa,filesz));expected=data[off:off+filesz]
 segments.append(dict(index=i,address=hex(pa),bytes=filesz,expected_sha256=hashlib.sha256(expected).hexdigest(),saved_ram_sha256=hashlib.sha256(actual).hexdigest(),matches=actual==expected))
assert before==(architectural_state(u),device_fingerprints(g),g['instruction_clock'].now(),g['kernel_instruction_estimate'])
proof=dict(checkpoint_sha256=latest['sha256'],count=latest['count'],image_sha256=SHA,segments=segments,all_file_payloads_match=all(s['matches'] for s in segments),guest_execution=False,scope='Read-only saved-RAM comparison. Matching bytes prove storage copy only, not authentication, remote CPU execution or hardware compatibility.')
atomic_json(ROOT/'outputs/verification/wcnss-loaded-5000m-checkpoint.json',proof)
print(json.dumps(proof,indent=2))
