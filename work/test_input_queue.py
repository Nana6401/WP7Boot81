from pathlib import Path
import ctypes as C,json
root=Path(__file__).resolve().parents[1]
class Key(C.Structure):_fields_=[('scan',C.c_uint16),('char',C.c_uint16)]
class Data(C.Structure):_fields_=[('key',Key),('shift',C.c_uint32),('toggle',C.c_uint8),('pad',C.c_uint8*3)]
class Queue(C.Structure):_fields_=[('head',C.c_uint32),('count',C.c_uint32),('toggle',C.c_uint32),('keys',Data*16)]
lib=C.CDLL(str(root/'work/input_host.dll'))
for name,types in [('reset',[C.POINTER(Queue)]),('push',[C.POINTER(Queue),C.POINTER(Data)]),
                   ('read_ex',[C.POINTER(Queue),C.POINTER(Data)]),('read_basic',[C.POINTER(Queue),C.POINTER(Key)]),
                   ('set_state',[C.POINTER(Queue),C.c_uint8])]:
    getattr(lib,name).argtypes=types;getattr(lib,name).restype=C.c_uint32
assert C.sizeof(Data)==12 and C.sizeof(Queue)==204
q=Queue();assert lib.reset(C.byref(q))==0
out=Data();C.memset(C.byref(out),0xcc,12);before=bytes(out)
assert lib.read_ex(C.byref(q),C.byref(out))==0x80000006 and bytes(out)==before
for i in range(16):
    value=Data(Key(i,i+65),0x80000001,0x80,(C.c_uint8*3)(1,2,3))
    assert lib.push(C.byref(q),C.byref(value))==0
assert lib.push(C.byref(q),C.byref(value))==0x80000009
for i in range(8):
    assert lib.read_ex(C.byref(q),C.byref(out))==0
    assert (out.key.scan,out.key.char,out.shift,out.toggle)==(i,i+65,0x80000001,0x80)
    assert bytes(out.pad)==b'\0'*3
for i in range(8):
    value=Data(Key(100+i,200+i),0,0,(C.c_uint8*3)())
    assert lib.push(C.byref(q),C.byref(value))==0
basic=Key()
for i in range(8,16):
    assert lib.read_basic(C.byref(q),C.byref(basic))==0
    assert (basic.scan,basic.char)==(i,i+65)
for i in range(8):
    assert lib.read_basic(C.byref(q),C.byref(basic))==0
    assert (basic.scan,basic.char)==(100+i,200+i)
assert lib.set_state(C.byref(q),0x82)==0 and q.toggle==0x82
assert lib.set_state(C.byref(q),0x08)==0x80000003 and q.toggle==0x82
assert lib.reset(C.byref(q))==0 and q.count==0
report=dict(passed=True,key_data_bytes=12,empty_returns_not_ready_without_writing_output=True,
            fifo_wraparound_and_full_queue=True,basic_extended_key_compatibility=True,
            key_modifier_preservation=True,toggle_state_validation=True,
            backend='Software queue only; no Lumia keypad or event driver')
(root/'outputs/bootloader/analysis/input-queue-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
