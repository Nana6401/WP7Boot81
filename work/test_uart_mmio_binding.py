from pathlib import Path
import ctypes,json
root=Path.cwd();dll=ctypes.CDLL(str(root/'work/uart_host.dll'))
READ=ctypes.CFUNCTYPE(ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32);WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32);BARRIER=ctypes.CFUNCTYPE(None,ctypes.c_void_p)
class IO(ctypes.Structure):_fields_=[('context',ctypes.c_void_p),('read',READ),('write',WRITE),('barrier',BARRIER)]
class Port(ctypes.Structure):_fields_=[('registers',ctypes.c_void_p),('mapped_bytes',ctypes.c_uint32),('io',IO)]
dll.bind_port.argtypes=[ctypes.POINTER(Port),ctypes.c_void_p,ctypes.c_uint32];dll.bind_port.restype=ctypes.c_uint32
dll.transmit.argtypes=[ctypes.POINTER(IO),ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)];dll.transmit.restype=ctypes.c_uint32
port=Port();regs=(ctypes.c_uint32*64)();address=ctypes.addressof(regs)
for pointer,length in [(None,256),(address+1,256),(address,0x70),(address,0x101),(address,8192),((1<<64)-4,256)]:assert dll.bind_port(ctypes.byref(port),pointer,length)==1
assert dll.bind_port(ctypes.byref(port),address,256)==0
regs[2]=12;data=ctypes.create_string_buffer(b'ABCDEFGHI');n=ctypes.c_uint32()
assert dll.transmit(ctypes.byref(port.io),data,9,4,ctypes.byref(n))==0 and n.value==9
assert regs[0x40//4]==9 and regs[0x10//4]==0x300 and regs[0x70//4]==0x49
report=dict(passed=True,mapped_pointer_alignment_and_window_validation=True,overflow_rejected=True,native_C_MMIO_callbacks_transmit=True,scope='Mapped host array; no physical MMIO or NT resource mapping')
(root/'outputs/driver-port/uart/mmio-tests.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
