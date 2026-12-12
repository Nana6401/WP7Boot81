from pathlib import Path
import ctypes,sys,struct,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'work/analysis-deps'))
import pefile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
from capstone.arm import ARM_OP_IMM

class Result(ctypes.Structure):
    _fields_=[(n,ctypes.c_uint32) for n in ['image_size','preferred_base','entry_address','highlow_count','thumb_mov32_count']]
lib=ctypes.CDLL(str(root/'work/pe32_host_minimal.dll'))
fn=lib.map_image
fn.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.POINTER(Result)]
fn.restype=ctypes.c_int

raw=(root/'outputs/extracted/lumia520-efiesp/EFI/Boot/bootarm.efi').read_bytes()
pe=pefile.PE(data=raw)
size=pe.OPTIONAL_HEADER.SizeOfImage
reference=pe.get_memory_mapped_image().ljust(size,b'\0')
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB);cs.detail=True
def load(data,base,capacity=size):
    src=ctypes.create_string_buffer(data)
    dst=ctypes.create_string_buffer(b'\xa5'*(size+8192))
    result=Result()
    status=fn(src,len(data),ctypes.addressof(dst)+4096,capacity,base,ctypes.byref(result))
    assert dst.raw[:4096]==b'\xa5'*4096 and dst.raw[4096+size:4096+size+4096]==b'\xa5'*4096
    return status,dst.raw[4096:4096+size],result

status,mapped,r=load(raw,pe.OPTIONAL_HEADER.ImageBase)
assert status==0,status
assert mapped==reference,'Preferred-base section map differs from pefile'
results=[]
for base in [0x01000000,0x18000000]:
    status,mapped,r=load(raw,base)
    assert status==0,status
    delta=(base-pe.OPTIONAL_HEADER.ImageBase)&0xffffffff
    count3=count7=0
    for block in pe.DIRECTORY_ENTRY_BASERELOC:
        for relocation in block.entries:
            a=relocation.rva
            if relocation.type==0: continue
            if relocation.type==3:
                before=struct.unpack_from('<I',reference,a)[0]
                after=struct.unpack_from('<I',mapped,a)[0]
                assert after==(before+delta)&0xffffffff
                count3+=1
            elif relocation.type==7:
                before=list(cs.disasm(reference[a:a+8],a))
                after=list(cs.disasm(mapped[a:a+8],a))
                assert [i.mnemonic for i in before]==['movw','movt']
                assert [i.mnemonic for i in after]==['movw','movt']
                assert [i.operands[0].reg for i in before]==[i.operands[0].reg for i in after]
                old=before[0].operands[1].imm|(before[1].operands[1].imm<<16)
                new=after[0].operands[1].imm|(after[1].operands[1].imm<<16)
                assert new==(old+delta)&0xffffffff
                count7+=1
            else: raise AssertionError('Unexpected input relocation')
    assert r.entry_address==base+pe.OPTIONAL_HEADER.AddressOfEntryPoint
    assert (r.highlow_count,r.thumb_mov32_count)==(count3,count7)
    results.append(dict(base=hex(base),entry=hex(r.entry_address),highlow_verified=count3,thumb_pairs_verified=count7))

negative=[]
for name,data,capacity in [('truncated',raw[:100],size),('small destination',raw,size-1)]:
    status,_,_=load(data,0x01000000,capacity)
    assert status!=0
    negative.append(dict(case=name,status=status))
bad=bytearray(raw)
struct.pack_into('<H',bad,pe.OPTIONAL_HEADER.get_field_absolute_offset('Subsystem'),16)
status,_,_=load(bytes(bad),0x01000000)
assert status==2
negative.append(dict(case='Windows boot subsystem rejected as ordinary EFI application',status=status))
bad=bytearray(raw)
reloc_rva=pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress
reloc_raw=pe.get_offset_from_rva(reloc_rva)
struct.pack_into('<I',bad,reloc_raw,size+0x1000)
status,_,_=load(bytes(bad),0x01000000)
assert status==4
negative.append(dict(case='out-of-image relocation',status=status))
for name,entry in [('entry in headers',1),('entry outside executable sections',pe.sections[-1].VirtualAddress|1),('unaligned ARM entry',2)]:
    bad=bytearray(raw)
    struct.pack_into('<I',bad,pe.OPTIONAL_HEADER.get_field_absolute_offset('AddressOfEntryPoint'),entry)
    status,_,_=load(bytes(bad),0x01000000)
    assert status!=0,(name,status)
    negative.append(dict(case=name,status=status))
status,_,_=load(raw,0x01000001)
assert status!=0
negative.append(dict(case='unaligned image load base',status=status))

report=dict(passed=True,preferred_base_map_matches_pefile=True,relocations=results,negative_cases=negative,
            limitation='Host execution of same portable C source; ARM object compiled separately. No EFI services, authentication, firmware integration or WP8.1 boot claimed.')
(root/'outputs/bootloader/analysis/pe32-mapper-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
