from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'work/analysis-deps');import pefile
path=Path('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');p=pefile.PE(str(path));sites=[]
for section in p.sections:
 if section.Characteristics&0x20000000:
  data=section.get_data();sites.extend(section.VirtualAddress+i for i in range(0,len(data)-1,2) if data[i:i+2]==b'\x10\xbf')
Path('outputs/driver-port/cpu-experiments/hal-yield-sites.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scope='Aligned Thumb YIELD encodings in donor HAL executable sections; emulation applies only when executed as a 2-byte Thumb instruction',rvas=sites),indent=2))
p=Path('work/probe_efi_entry.py');s=p.read_text().replace('Handle one verified donor HAL YIELD as a no-op','Handle verified donor HAL Thumb YIELD hints as no-ops').replace('One verified HAL hint site, single emulated CPU only','Verified HAL Thumb hint sites, single emulated CPU only')
old='''        hint=hal_base+0x7362
        assert debug_read(u,hint,2)==bytes.fromhex('10bf'),'HAL YIELD site mismatch'
        yield_hint_emulation['address']=hex(hint)
        def yield_hint(uc,address,size,data):
            yield_hint_emulation['count']+=1
            uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
        u.hook_add(UC_HOOK_CODE,yield_hint,begin=hint,end=hint)'''
new='''        hint_plan=json.loads((root/'outputs/driver-port/cpu-experiments/hal-yield-sites.json').read_text())
        yield_hint_emulation['executed_rvas']={}
        def yield_hint(uc,address,size,rva):
            if size!=2 or not uc.reg_read(UC_ARM_REG_CPSR)&32:return
            assert debug_read(uc,address,2)==bytes.fromhex('10bf'),'Executed HAL hint bytes changed'
            yield_hint_emulation['count']+=1
            key=hex(rva);yield_hint_emulation['executed_rvas'][key]=yield_hint_emulation['executed_rvas'].get(key,0)+1
            uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
        for rva in hint_plan['rvas']:
            address=hal_base+rva
            # Some literal encodings may relocate; validate actual bytes on execution.
            u.hook_add(UC_HOOK_CODE,yield_hint,rva,begin=address,end=address)'''
assert old in s;s=s.replace(old,new);p.write_text(s)
