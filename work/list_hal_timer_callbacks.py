import json
s=json.load(open('outputs/driver-port/cpu-experiments/hal-public-symbols.json'))
for r in s:
 if any(x in r['name'].lower() for x in ['readcounter','querycounter','timerread','timerquery','armread','timerstall','cyclecounter']):print(hex(r['rva']),r['name'])
