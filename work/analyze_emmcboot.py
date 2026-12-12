from pathlib import Path
import sys, struct, json, hashlib

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'work/analysis-deps'), str(root/'work/extract-wince-rom')]
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
import winmob_extract.xip as xip

out = root/'outputs/bootloader/analysis'
out.mkdir(parents=True, exist_ok=True)
path = root/'outputs/device-backup/image3/emmcboot.mbn'
image = path.read_bytes()
fields = struct.unpack_from('<20I', image)
assert fields[0:2] == (5, 3)
assert len(image) == fields[5] + 80
payload = image[80:]
assert fields[3] == 0
cs = Cs(CS_ARCH_ARM, CS_MODE_ARM)
summary = dict(sha256=hashlib.sha256(image).hexdigest(), header_size=80,
               image_id=fields[0], version=fields[1], load_address=fields[3],
               image_size=fields[4], code_size=fields[5], signature_size=fields[7],
               certificate_size=fields[9], cookie=hex(fields[10]), regions=[])
original_finder = xip.find_all_ecec
for index, marker in enumerate((0x1040, 0xa040)):
    assert payload[marker:marker+4] == b'ECEC'
    ptoc, relative = struct.unpack_from('<II', payload, marker+4)
    romhdr = marker-0x40+relative
    assert romhdr == ptoc
    metadata = {}
    xip.find_all_ecec = lambda data, limit=None, m=marker, p=ptoc, r=relative: [(m,p,r)]
    xip.extract_xip_regions(payload, 0, str(out/f'xip-{index}'), rom_meta=metadata, machine_override=0x1c2)
    (out/f'xip-{index}.json').write_text(json.dumps(metadata, indent=2))
    summary['regions'].append(dict(marker=hex(marker), romhdr=hex(romhdr), metadata=f'xip-{index}.json'))
xip.find_all_ecec = original_finder

# Local ARM views only: do not interpret entire mixed code/data image as ARM.
for start, end in [(0,4),(0x1000,0x1004),(0x3038,0x32c4),(0x26b0,0x26b8),(0xa000,0xa004),(0x37000,0x37040),(0xb000,0xb028),(0xb030,0xb038)]:
    lines = [f'{i.address:08x}: {i.bytes.hex():8} {i.mnemonic:10} {i.op_str}' for i in cs.disasm(payload[start:end],start)]
    (out/f'arm-{start:08x}.txt').write_text('\n'.join(lines))
thumb = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
lines = [f'{i.address:08x}: {i.bytes.hex():8} {i.mnemonic:10} {i.op_str}' for i in thumb.disasm(payload[0x21a0:0x228e],0x21a0)]
(out/'thumb-000021a0.txt').write_text('\n'.join(lines))
dispatcher = struct.unpack_from('<I', payload, 0xb038)[0]
assert dispatcher == 0xf22d
lines = [f'{i.address:08x}: {i.bytes.hex():8} {i.mnemonic:10} {i.op_str}' for i in thumb.disasm(payload[0xf22c:0xf32c],0xf22c)]
(out/'thumb-0000f22c.txt').write_text('\n'.join(lines))
summary['observed_internal_entry_chain'] = ['ARM 0', 'ARM 0x1000', 'ARM 0x3038', 'Thumb 0x21a0', 'ARM 0x26b0 with R0=0xa000', 'ARM 0xa000', 'ARM 0x37000', 'ARM 0xb000', 'Thumb 0xf22c']

# Candidate literal references only, not proof of execution or active handoff.
constants = [0x43454345, 0x80500000, 0x80000000, 0x10000000]
references = {}
for value in constants:
    needle = struct.pack('<I',value)
    references[hex(value)] = [hex(i) for i in range(0,len(payload)-3,4) if payload[i:i+4] == needle]
summary['candidate_literal_locations'] = references
(out/'emmcboot-summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary,indent=2))
