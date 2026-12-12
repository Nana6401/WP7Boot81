"""Query-only legacy Qualcomm DLOAD probe: parameters, software version, memory-debug directory.
Never sends reset, powerdown, write, erase, unlock, execute, or mode-switch commands.
"""
from pathlib import Path
import sys,time,json,importlib.util
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'work/analysis-deps'))
import serial
from serial.tools import list_ports
spec=importlib.util.spec_from_file_location('framing',Path(__file__).with_name('capture_smem.py'))
framing=importlib.util.module_from_spec(spec);spec.loader.exec_module(framing)

def main():
    candidates=[p for p in list_ports.comports() if p.vid==0x05c6 and p.pid==0x9006]
    if len(candidates)!=1:raise RuntimeError('Expected exactly one 05C6:9006 serial interface')
    report=dict(port=candidates[0].device,queries=[],firmware_written=False,ram_read=False)
    with serial.Serial(candidates[0].device,115200,timeout=.1,write_timeout=2,rtscts=True,dsrdtr=True) as port:
        pending=bytearray()
        for command,name,expected in [(7,'parameters',8),(12,'software_version',13),(16,'memory_debug_directory',17)]:
            assert command in (7,12,16)
            query=dict(command=hex(command),name=name,responses=[])
            port.write(b'\x7e'+framing.encode(bytes([command])));port.flush()
            deadline=time.monotonic()+3
            received=False
            while time.monotonic()<deadline and not received:
                pending.extend(port.read(4096))
                if len(pending)>65536:raise RuntimeError('Excess frame data')
                while b'\x7e' in pending:
                    end=pending.index(0x7e)+1
                    packet=bytes(pending[:end]);del pending[:end]
                    if packet==b'\x7e':continue
                    try:payload=framing.decode(packet)
                    except ValueError:continue
                    result=dict(hex=payload.hex(),opcode=hex(payload[0]))
                    if payload[0]==3 and len(payload)>=3:
                        result['nak_reason']=int.from_bytes(payload[1:3],'big')
                        received=True
                    elif payload[0]==expected:received=True
                    query['responses'].append(result)
                if received:break
            query['received_expected_or_nak']=received
            report['queries'].append(query)
            print(json.dumps(query),flush=True)
    directory=root/'outputs/bootloader/live-capture';directory.mkdir(exist_ok=True)
    (directory/'dload-probe.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main()
