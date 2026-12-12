"""Read-only DLOAD RAM-table capture. Only commands 07, 0C, 10, 12 allowed."""
from pathlib import Path
import sys,time,json,struct,hashlib,importlib.util,argparse
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'work/analysis-deps'))
import serial
from serial.tools import list_ports
spec=importlib.util.spec_from_file_location('framing',Path(__file__).with_name('capture_smem.py'))
framing=importlib.util.module_from_spec(spec);spec.loader.exec_module(framing)

class Dload:
    def __init__(self,port):self.port=port;self.pending=bytearray();self.trace=[];self.regions=[];self.metadata_ranges=[]
    def request(self,command,body=b''):
        if command not in (7,12,16,18):raise ValueError('Command outside read-only DLOAD allowlist')
        if command!=18 and body:raise ValueError('Unexpected query payload')
        if command==18:
            if len(body)!=6:raise ValueError('Invalid bounded read request')
            address,count=struct.unpack('>IH',body)
            allowed_smem=0x100000<=address<address+count<=0x200000
            allowed_fingerprint=0x4500000<=address<address+count<=0x4500040
            allowed_context=0x45c06b8<=address<address+count<=0x45c06c8
            allowed_banks=0x45bb99c<=address<address+count<=0x45bb9bc
            allowed_metadata=any(start<=address<address+count<=start+length for start,length in self.metadata_ranges)
            if not 1<=count<=2048 or not (allowed_smem or allowed_fingerprint or allowed_context or allowed_banks or allowed_metadata):
                raise ValueError('Read outside bounded SMEM window')
            if not any(r['start']<=address and address+count<=r['start']+r['bytes'] for r in self.regions):
                raise ValueError('SMEM address not advertised as readable by the device')
        expected={7:8,12:13,16:17,18:19}[command]
        self.port.write(b'\x7e'+framing.encode(bytes([command])+body));self.port.flush()
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            self.pending.extend(self.port.read(4096))
            if len(self.pending)>65536:raise RuntimeError('Excess frame data')
            while b'\x7e' in self.pending:
                end=self.pending.index(0x7e)+1
                packet=bytes(self.pending[:end]);del self.pending[:end]
                if packet==b'\x7e':continue
                try:response=framing.decode(packet)
                except ValueError:continue
                if response[0]==3:
                    reason=int.from_bytes(response[1:3],'big')
                    self.trace.append(dict(command=hex(command),response=response.hex(),nak=reason))
                    raise RuntimeError(f'DLOAD rejected command {command:#x}, reason {reason:#x}')
                if response[0]==expected:
                    self.trace.append(dict(command=hex(command),response=response.hex()))
                    return response
        raise TimeoutError(f'No DLOAD response to {command:#x}')
    def directory(self):
        response=self.request(16)
        if len(response)<3:raise ValueError('Short memory directory')
        length=struct.unpack_from('>H',response,1)[0]
        if length!=len(response)-3:raise ValueError('Memory directory length mismatch')
        offset=3;regions=[]
        while offset<len(response):
            if len(response)-offset<11:raise ValueError('Truncated memory region')
            preference,start,size=struct.unpack_from('>BII',response,offset);offset+=9
            end=response.index(0,offset);name=response[offset:end].decode('ascii');offset=end+1
            end=response.index(0,offset);filename=response[offset:end].decode('ascii');offset=end+1
            if not size or start+size>0x100000000:raise ValueError('Invalid memory region extent')
            regions.append(dict(save_preference=preference,start=start,bytes=size,name=name,filename=filename))
        self.regions=regions
        return regions
    def read(self,address,count):
        response=self.request(18,struct.pack('>IH',address,count))
        # Legacy framed read response is command + BE address/length + data.
        if len(response)<7:raise ValueError(f'Short memory response: {response.hex()}')
        returned_address,returned_count=struct.unpack_from('>IH',response,1)
        if returned_address!=address or returned_count!=count or len(response)!=7+count:
            raise ValueError(f'Memory response format/address/count mismatch: {response.hex()}')
        return response[7:]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--banks-only',action='store_true',help='Capture validated live bank records without requiring a usable SMEM ownership table')
    options=parser.parse_args()
    ports=[p for p in list_ports.comports() if p.vid==0x05c6 and p.pid==0x9006]
    if len(ports)!=1:raise RuntimeError('Expected one 05C6:9006 serial interface')
    output=root/'outputs/bootloader/live-capture';output.mkdir(exist_ok=True)
    report=dict(port=ports[0].device,protocol='legacy Qualcomm DLOAD',read_only=True,live_table_captured=False)
    with serial.Serial(ports[0].device,115200,timeout=.1,write_timeout=2,rtscts=True,dsrdtr=True) as port:
        device=Dload(port)
        try:
            report['parameters_hex']=device.request(7).hex()
            report['version_hex']=device.request(12).hex()
            report['memory_debug_regions']=device.directory()
            fingerprint=device.read(0x4500000,32)
            backup_code=(root/'work/device-partitions/1.img').read_bytes()[40:]
            expected=backup_code[:32]
            report['osbl_fingerprint']=dict(address='0x4500000',live_hex=fingerprint.hex(),backup_hex=expected.hex(),matches=fingerprint==expected)
            print('Live OSBL prefix:',fingerprint.hex(),'matches backup:',fingerprint==expected,flush=True)
            if fingerprint!=expected:raise RuntimeError('Live OSBL does not match backed-up entry code')
            code_checks=[]
            for code_address,length in [(0x45045b8,0x334),(0x450d144,0x98),(0x45037ec,0x30)]:
                device.metadata_ranges.append((code_address,length))
                live_code=device.read(code_address,length)
                expected_code=backup_code[code_address-0x4500000:code_address-0x4500000+length]
                if live_code!=expected_code:raise RuntimeError(f'Live code differs at {code_address:#x}')
                code_checks.append(dict(address=hex(code_address),bytes=length,sha256=hashlib.sha256(live_code).hexdigest(),matches_backup=True))
            report['relevant_live_code_fingerprints']=code_checks
            device.metadata_ranges.append((0,48))
            boot_info=device.read(0,48)
            report['boot_info_header_hex']=boot_info.hex()
            context=device.read(0x45c06b8,16)
            disabled,smem_base,heap,toc=struct.unpack('<4I',context)
            report['smem_context']=dict(address='0x45c06b8',allocator_disabled=disabled,base=hex(smem_base),heap=hex(heap),allocation_table=hex(toc))
            print('Live SMEM context:',report['smem_context'],flush=True)
            if disabled not in (0,1) or smem_base!=0x100000 or not smem_base<=toc<toc+403*16<=0x200000:
                raise RuntimeError('Live SMEM context failed bounded pointer checks')
            bank_info=device.read(0x45bb99c,32)
            report['raw_bank_info_hex']=bank_info.hex()
            bank_count,bank_pointer=struct.unpack_from('<II',bank_info)
            if not 1<=bank_count<=4 or not 0x4500000<=bank_pointer<bank_pointer+bank_count*8<=0x4700000:
                raise RuntimeError('Raw bank pointer/count failed bounded OSBL-data checks')
            device.metadata_ranges.append((bank_pointer,bank_count*8))
            bank_data=device.read(bank_pointer,bank_count*8)
            if bank_data!=device.read(bank_pointer,bank_count*8) or bank_info[:8]!=device.read(0x45bb99c,8):
                raise RuntimeError('Raw bank metadata changed across reads')
            banks=[dict(start=hex(a),bytes=mb<<20) for a,mb in struct.iter_unpack('<II',bank_data)]
            for bank in banks:
                if not bank['bytes'] or int(bank['start'],16)+bank['bytes']>0x100000000:raise RuntimeError('Invalid live RAM bank')
            report['live_bank_records']=dict(pointer=hex(bank_pointer),hex=bank_data.hex(),banks=banks)
            bank_evidence=dict(protocol='Qualcomm legacy DLOAD memory read',port=ports[0].device,
                               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),
                               stable_duplicate_reads=True,banks=banks,total_ram_bytes=sum(b['bytes'] for b in banks),
                               source_pointer=hex(bank_pointer),source_hex=bank_data.hex(),
                               relevant_code_fingerprints=code_checks,firmware_written=False,
                               boot_info_header_hex=boot_info.hex(),
                               allocation_ownership_validated=False)
            (output/'physical-ram-banks.json').write_text(json.dumps(bank_evidence,indent=2))
            print('Live RAM banks:',banks,flush=True)
            report['bank_capture_complete']=True
            if options.banks_only:
                print('SUCCESS: stable live RAM bank evidence saved; no ownership-table claim.',flush=True)
                return
            report['smem_header_hex']=device.read(0x100000,128).hex()
            report['first_allocation_entries_hex']=device.read(toc,64).hex()
            print('SMEM header:',report['smem_header_hex'],flush=True)
            print('First allocation entries:',report['first_allocation_entries_hex'],flush=True)
            print('Bank info:',report['raw_bank_info_hex'],flush=True)
            entry_address=toc+402*16
            entry=device.read(entry_address,16)
            print('SMEM allocation entry:',entry.hex(),flush=True)
            allocated,offset,size,reserved=struct.unpack('<4I',entry)
            report['allocation_entry']=dict(address=hex(entry_address),allocated=allocated,offset=hex(offset),bytes=size)
            if not allocated or offset&3 or size!=1816 or offset<0x2000 or offset+size>0x100000:
                raise RuntimeError('Live table layout differs from expected legacy format; no RAM scan attempted')
            address=0x100000+offset
            first=device.read(address,size);second=device.read(address,size)
            if first!=second or device.read(entry_address,16)!=entry:raise RuntimeError('RAM table changed during capture')
            parsed=framing.parse_table(first)
            stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
            path=output/f'smem-ram-dload-{stamp}.bin'
            with path.open('xb') as file:file.write(first)
            report.update(live_table_captured=True,table_address=hex(address),sha256=hashlib.sha256(first).hexdigest(),
                          file=str(path),table=parsed)
            path.with_suffix('.json').write_text(json.dumps(report,indent=2))
            print('SUCCESS:',path,flush=True)
        except Exception as error:
            report['error']=str(error)
            raise
        finally:
            report['trace']=device.trace
            (output/'dload-capture-attempt.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print('CAPTURE STOPPED:',error,file=sys.stderr);sys.exit(1)
