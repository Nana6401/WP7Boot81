"""Bounded ARM32 runtime-map validation for the offline UEFI prototype."""
import struct
RUNTIME=0x8000000000000000
class RuntimeMapError(ValueError):
    def __init__(self,status,message):super().__init__(message);self.status=status

def validate_runtime_map(payload,stride,version,required):
    if version!=1 or stride<40 or stride%8 or not payload or len(payload)%stride or len(payload)>0x10000:
        raise RuntimeMapError(0x80000002,'Invalid descriptor layout')
    expected={(d['physical_start'],d['pages']):d for d in required}
    result=[];seen=set()
    for offset in range(0,len(payload),stride):
        kind,pad,physical,virtual,pages,attributes=struct.unpack_from('<IIQQQQ',payload,offset)
        if not attributes&RUNTIME:continue
        if pad or not pages or (physical|virtual)&4095 or physical+pages*4096>1<<32 or virtual+pages*4096>1<<32:
            raise RuntimeMapError(0x80000002,'Invalid ARM32 runtime range')
        key=(physical,pages)
        if key not in expected or kind!=expected[key]['type']:
            raise RuntimeMapError(0x8000000e,'Runtime range not present in exit map')
        if key in seen:raise RuntimeMapError(0x80000002,'Duplicate runtime range')
        seen.add(key)
        result.append(dict(type=kind,physical_start=physical,virtual_start=virtual,pages=pages,attributes=attributes))
    if seen!=set(expected):raise RuntimeMapError(0x80000011,'Missing required runtime mapping')
    end=0
    for item in sorted(result,key=lambda d:d['virtual_start']):
        if item['virtual_start']<end:raise RuntimeMapError(0x80000002,'Overlapping virtual runtime ranges')
        end=item['virtual_start']+item['pages']*4096
    return result

def convert_pointer(mapping,pointer):
    if pointer==0:return 0
    for item in mapping:
        if item['physical_start']<=pointer<item['physical_start']+item['pages']*4096:
            return item['virtual_start']+pointer-item['physical_start']
    raise RuntimeMapError(0x8000000e,'Pointer not in a runtime range')
