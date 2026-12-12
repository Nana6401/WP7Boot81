"""Read-only Qualcomm DIAG probe/capture. Sends only VERNO (0) and PEEKB (2).

No reset, unlock, memory write, NV write, flash or programmer commands.
Requires the connected 05C6:9006 diagnostic serial interface and pyserial.
"""
from pathlib import Path
import sys,struct,time,json,hashlib,argparse
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'work/analysis-deps'))

def crc16(data):
    crc=0xffff
    for value in data:
        crc^=value
        for _ in range(8):crc=(crc>>1)^ (0x8408 if crc&1 else 0)
    return crc^0xffff

def encode(data):
    packet=data+struct.pack('<H',crc16(data))
    return packet.replace(b'\x7d',b'\x7d\x5d').replace(b'\x7e',b'\x7d\x5e')+b'\x7e'

def decode(frame):
    if not frame.endswith(b'\x7e'):raise ValueError('Missing DIAG frame terminator')
    result=bytearray();escaped=False
    for value in frame[:-1]:
        if escaped:result.append(value^0x20);escaped=False
        elif value==0x7d:escaped=True
        else:result.append(value)
    if escaped or len(result)<3:raise ValueError('Incomplete DIAG frame')
    if crc16(result[:-2])!=struct.unpack_from('<H',result,len(result)-2)[0]:raise ValueError('Bad DIAG CRC')
    return bytes(result[:-2])

class ReadOnlyDiag:
    def __init__(self,port):self.port=port;self.pending=bytearray();self.command_count=0;self.received=bytearray()
    def request(self,payload):
        if not payload or payload[0] not in (0,2):raise ValueError('Command outside read-only allowlist')
        if payload[0]==0 and len(payload)!=1:raise ValueError('Invalid VERNO request')
        if payload[0]==2:
            if len(payload)!=7:raise ValueError('Invalid PEEKB request')
            address,count=struct.unpack_from('<IH',payload,1)
            if not 1<=count<=16 or address<0x100000 or address+count>0x200000:
                raise ValueError('Read outside bounded SMEM window')
        self.port.write(encode(payload));self.port.flush();self.command_count+=1
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            if b'\x7e' not in self.pending:
                chunk=self.port.read(4096)
                if len(self.received)<4096:self.received.extend(chunk[:4096-len(self.received)])
                if len(self.pending)+len(chunk)>65536:raise RuntimeError('Excess diagnostic framing data')
                self.pending.extend(chunk)
            while b'\x7e' in self.pending:
                end=self.pending.index(0x7e)+1
                packet=bytes(self.pending[:end]);del self.pending[:end]
                if packet==b'\x7e':continue
                try:response=decode(packet)
                except ValueError:continue
                if response[0]==payload[0]:return response
                if response[0] in (0x13,0x14,0x15,0x18,0x42,0x47):
                    raise RuntimeError(f'Device rejected read-only command {payload[0]:#x}: response {response.hex()}')
        raise TimeoutError(f'No validated response to DIAG command {payload[0]:#x}; no other command attempted')
    def peek(self,address,count):
        response=self.request(struct.pack('<BIH',2,address,count))
        if len(response)<7:raise RuntimeError('Short PEEKB response')
        returned_address,returned_count=struct.unpack_from('<IH',response,1)
        if returned_address!=address or returned_count!=count or len(response)<7+count:
            raise RuntimeError('PEEKB response address/count mismatch')
        return response[7:7+count]
    def read(self,address,length):
        return b''.join(self.peek(address+i,min(16,length-i)) for i in range(0,length,16))

def parse_table(table):
    if len(table)!=1816:raise ValueError('Unexpected legacy RAM table size')
    magic1,magic2,version,reserved,count=struct.unpack_from('<5I',table)
    if (magic1,magic2)!=(0x9da5e0a8,0xaf9ec4e2) or count>32:raise ValueError('RAM table header mismatch')
    regions=[]
    for i in range(count):
        name,start,size,attr,category,domain,kind,*rest=struct.unpack_from('<16s10I',table,20+i*56)
        if not size or start+size>0x100000000:raise ValueError('Invalid RAM partition extent')
        regions.append(dict(name=name.split(b'\0')[0].decode('ascii','replace'),physical_start=hex(start),
                            bytes=size,attribute=attr,category=category,domain=domain,type=kind,
                            allocation_approved=False))
    return dict(version=version,count=count,regions=regions,efi_map_validated=False)

def main():
    import serial
    from serial.tools import list_ports
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe-only',action='store_true',help='Send only the read-only version query')
    parser.add_argument('--hardware-flow',action='store_true',help='Use the RTS/CTS and DSR/DTR flow control used by QCSuper serial transport')
    options=parser.parse_args()
    candidates=[p for p in list_ports.comports() if p.vid==0x05c6 and p.pid==0x9006]
    if len(candidates)!=1:raise RuntimeError(f'Expected one Qualcomm 05C6:9006 serial port; found {len(candidates)}. Check diagnostic driver.')
    selected=candidates[0]
    directory=root/'outputs/bootloader/live-capture'
    directory.mkdir(exist_ok=True)
    report=dict(port=selected.device,description=selected.description,hardware_id=selected.hwid,
                utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),read_only=True,live_table_captured=False)
    report['hardware_flow']=options.hardware_flow
    port=serial.Serial(port=None,baudrate=115200,timeout=0.2,write_timeout=2,
                       rtscts=options.hardware_flow,dsrdtr=options.hardware_flow)
    port.dtr=options.hardware_flow;port.rts=options.hardware_flow;port.port=selected.device
    diag=None
    try:
        port.open();diag=ReadOnlyDiag(port)
        version=diag.request(b'\0')
        report['version_response_hex']=version.hex()
        print(f'Validated DIAG version response from {selected.device}.',flush=True)
        if options.probe_only:return
        entry_address=0x100000+0x19f0
        entry=diag.read(entry_address,16)
        allocated,offset,size,reserved=struct.unpack('<4I',entry)
        report['allocation_entry']=dict(address=hex(entry_address),allocated=allocated,offset=hex(offset),bytes=size)
        if not allocated or offset&3 or size!=1816 or offset<0x2000 or offset+size>0x100000:
            raise RuntimeError('Live SMEM item 402 does not match the expected bounded layout; stopped without scanning RAM')
        address=0x100000+offset
        first=diag.read(address,size)
        second=diag.read(address,size)
        entry_after=diag.read(entry_address,16)
        if first!=second or entry!=entry_after:raise RuntimeError('SMEM changed across reads; capture not accepted')
        decoded=parse_table(first)
        stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
        output=directory/f'smem-ram-{stamp}.bin'
        with output.open('xb') as file:file.write(first)
        report.update(live_table_captured=True,table_address=hex(address),sha256=hashlib.sha256(first).hexdigest(),
                      file=str(output),table=decoded)
        output.with_suffix('.json').write_text(json.dumps(report,indent=2))
        print(f'SUCCESS: {size}-byte stable RAM table captured: {output}')
    except Exception as error:
        report['error']=str(error)
        if diag is not None:report['received_prefix_hex']=diag.received.hex()
        raise
    finally:
        port.close()
        (directory/'last-attempt.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(f'CAPTURE STOPPED: {error}',file=sys.stderr)
        sys.exit(1)
