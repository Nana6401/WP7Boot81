"""Deterministic allocator audit against an independent per-page ownership oracle."""
from pathlib import Path
import sys,ctypes as C,random,json
root=Path(__file__).resolve().parents[1]
# Importing also reruns the existing contract/fixture tests.
sys.path.insert(0,str(root/'work'))
from test_memory_map import lib,Map,Descriptor
rng=random.Random(801520)
base=0x200000;page=4096
oracle=[0]*32+[7]*128+[0]*16+[7]*96
original=list(oracle)
descs=(Descriptor*4)(Descriptor(0,0,base,0,32,8),Descriptor(7,0,base+32*page,0,128,8),
                     Descriptor(0,0,base+160*page,0,16,8),Descriptor(7,0,base+176*page,0,96,8))
state=Map();assert lib.map_init(C.byref(state),descs,4)==0
allocations={};successes=0;failures=0
def verify():
    reconstructed=[];expected_address=base
    for d in state.descriptors[:state.count]:
        assert d.physical_start==expected_address and d.pages>0
        assert d.physical_start%page==0 and d.virtual_start==0
        reconstructed.extend([d.type]*d.pages)
        expected_address+=d.pages*page
    assert reconstructed==oracle
    assert all(oracle[i]==0 for i,value in enumerate(original) if value==0)
for _ in range(2000):
    before=bytes(state);key=state.key
    if allocations and rng.random()<.4:
        start=rng.choice(list(allocations));count=allocations[start]
        status=lib.release_pages(C.byref(state),base+start*page,count)
        assert status==0
        oracle[start:start+count]=[7]*count
        del allocations[start];successes+=1
        assert state.key!=key
    else:
        mode=rng.randrange(3);count=rng.randint(1,12)
        input_address=base+rng.randrange(len(oracle))*page
        if mode==1:input_address+=rng.randrange(page)
        possible=[]
        for start in range(len(oracle)-count+1):
            if oracle[start:start+count]!=[7]*count:continue
            if mode==2 and base+start*page!=input_address:continue
            if mode==1 and base+(start+count)*page-1>input_address:continue
            possible.append(start)
        expected=(max(possible) if mode==1 else min(possible)) if possible else None
        address=C.c_uint64(input_address)
        status=lib.allocate_pages(C.byref(state),mode,2,count,C.byref(address))
        if status==0:
            assert expected is not None
            assert address.value==base+expected*page
            oracle[expected:expected+count]=[2]*count
            allocations[expected]=count;successes+=1
            assert state.key!=key
        else:
            assert expected is None or status==0x80000009,'Unexpected failure despite a usable range'
            assert bytes(state)==before,'Failed allocation mutated map state'
            failures+=1
    verify()
report=dict(passed=True,seed=801520,operations=2000,successful_mutations=successes,
            rejected_allocations=failures,independent_per_page_oracle=True,
            reserved_pages_never_allocated=True,failed_allocations_leave_state_unchanged=True,
            physical_phone_allocation_tested=False)
(root/'outputs/verification/allocator-oracle.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
