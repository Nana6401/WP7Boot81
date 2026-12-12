from pathlib import Path
import ctypes,json
root=Path.cwd();dll=ctypes.CDLL(str(root/'work/uart_host.dll'))
READ=ctypes.CFUNCTYPE(ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32)
WRITE=ctypes.CFUNCTYPE(None,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32)
BARRIER=ctypes.CFUNCTYPE(None,ctypes.c_void_p)
class IO(ctypes.Structure):_fields_=[('context',ctypes.c_void_p),('read',READ),('write',WRITE),('barrier',BARRIER)]
dll.transmit.argtypes=[ctypes.POINTER(IO),ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)];dll.transmit.restype=ctypes.c_uint32

def run(data,budget,statuses,interrupt=0):
 events=[];position=0
 @READ
 def read(context,offset):
  nonlocal position
  events.append(('read',offset))
  if offset==0x14:return interrupt
  value=statuses[min(position,len(statuses)-1)];position+=1;return value
 @WRITE
 def write(context,offset,value):events.append(('write',offset,value))
 @BARRIER
 def barrier(context):events.append(('barrier',))
 io=IO(None,read,write,barrier);buf=ctypes.create_string_buffer(data) if data is not None else None;accepted=ctypes.c_uint32(99)
 status=dll.transmit(ctypes.byref(io),buf,len(data) if data is not None else 1,budget,ctypes.byref(accepted))
 return status,accepted.value,events
status,n,events=run(b'A\nBCD',4,[12]);assert status==0 and n==5
writes=[e for e in events if e[0]=='write'];assert writes==[('write',0x40,5),('write',0x10,0x300),('write',0x70,0x43420a41),('write',0x70,0x44)]
assert events[3]==('barrier',)
status,n,events=run(b'A',3,[0]);assert status==2 and n==0 and len(events)==6 and not any(e[0]=='write' for e in events)
status,n,events=run(b'ABCDEFGH',3,[8,4,0]);assert status==2 and n==4
assert len([e for e in events if e[0]=='write' and e[1]==0x70])==1
status,n,events=run(b'A',2,[4],interrupt=128);assert status==0 and n==1
for data,budget in [(None,1),(b'A',0),(b'A'*4097,5)]:
 status,n,events=run(data,budget,[12]);assert status==1 and n==0 and not events
status,n,events=run(b'',0,[0]);assert status==0 and n==0 and not events
report=dict(passed=True,packing_binary_data_and_final_partial_word=True,no_implicit_newline_conversion=True,total_poll_budget_bounded=True,pre_transfer_timeout_has_no_writes=True,partial_transfer_reports_accepted_bytes=True,interrupt_ready_fallback=True,invalid_and_oversize_requests_have_no_IO=True,scope='Host MMIO model only; no physical UART or NT registration')
(root/'outputs/driver-port/uart/host-tests.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
