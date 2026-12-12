import json
p=json.load(open('outputs/bootloader/analysis/efi-timer-backend-trace.json'))
for r in p['requests']:
 if r.get('allocated_address') in ['0x2000000','0x2c00000']:print(r)
print(json.load(open('outputs/bootloader/analysis/phone-derived-efi-map.json'))['descriptors'])
