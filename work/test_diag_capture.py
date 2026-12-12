from pathlib import Path
import importlib.util,struct,json
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('capture',root/'outputs/bootloader/capture_smem.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert m.crc16(b'123456789')==0x906e
assert m.decode(m.encode(bytes(range(256))))==bytes(range(256))
class Wire:
    def __init__(self,response):self.response=response;self.sent=[]
    def write(self,data):self.sent.append(data)
    def flush(self):pass
    def read(self,n):data=self.response;self.response=b'';return data
address=0x1019f0
wire=Wire(m.encode(struct.pack('<BIH',2,address,16)+bytes(range(16))))
diag=m.ReadOnlyDiag(wire)
assert diag.peek(address,16)==bytes(range(16))
assert m.decode(wire.sent[0])==struct.pack('<BIH',2,address,16)
for payload in [b'\x05',b'\x3a',struct.pack('<BIH',2,0,16),struct.pack('<BIH',2,0x100000,17)]:
    previous=len(wire.sent)
    try:diag.request(payload)
    except ValueError:pass
    else:raise AssertionError('Forbidden request accepted')
    assert len(wire.sent)==previous
table=bytearray(1816)
struct.pack_into('<5I',table,0,0x9da5e0a8,0xaf9ec4e2,1,0,1)
struct.pack_into('<16s10I',table,20,b'APPS',0x200000,0x3c00000,1,6,1,5,0,0,0,0)
parsed=m.parse_table(table)
assert parsed['count']==1 and not parsed['regions'][0]['allocation_approved']
report=dict(passed=True,crc_known_vector=True,frame_escape_roundtrip=True,
            read_response_address_count_checked=True,write_and_mode_change_commands_blocked=True,
            reads_restricted_to_smem_window=True,synthetic_fixture_not_promoted_to_approved_memory=True)
(root/'outputs/bootloader/analysis/diag-reader-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
