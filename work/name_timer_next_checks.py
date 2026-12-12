import json
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'))
for r in [0xa184,0x777c,0x86f8]:print(hex(r),[x for x in s if x['rva']<=r][-1])
