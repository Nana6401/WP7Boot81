from pathlib import Path
import importlib.util,struct,json
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('dload',root/'outputs/bootloader/capture_dload_smem.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Wire:
    def __init__(self,payload):self.data=b'\x7e'+m.framing.encode(payload);self.sent=[]
    def write(self,data):self.sent.append(data)
    def flush(self):pass
    def read(self,n):data=self.data;self.data=b'';return data
wire=Wire(bytes.fromhex('030006'))
try:m.Dload(wire).request(7)
except RuntimeError as error:assert '0x6' in str(error)
else:raise AssertionError('DLOAD NAK was ignored')
saved=json.loads((root/'outputs/bootloader/live-capture/dload-probe.json').read_text())
directory=bytes.fromhex(saved['queries'][2]['responses'][0]['hex'])
device=m.Dload(Wire(directory));regions=device.directory()
assert regions[0]['start']==0 and regions[0]['bytes']==0x10000000
assert regions[1]['start']==0x40000000 and regions[1]['bytes']==0x10000000
for command in (1,4,5,10,11,14,15,0x3a):
    before=len(device.port.sent)
    try:device.request(command)
    except ValueError:pass
    else:raise AssertionError('Non-read command accepted')
    assert len(device.port.sent)==before
address=0x1019f0;data=bytes(range(16))
device.port=Wire(struct.pack('>BIH',19,address,16)+data)
assert device.read(address,16)==data
assert m.framing.decode(device.port.sent[0][1:])==struct.pack('>BIH',18,address,16)
report=dict(passed=True,recorded_device_directory_parsed=True,
            dload_nak_detected_instead_of_silent_timeout=True,
            memory_read_big_endian_address_and_length_validated=True,
            mutation_and_mode_change_commands_rejected=True)
(root/'outputs/bootloader/analysis/dload-reader-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
