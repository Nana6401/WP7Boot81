from pathlib import Path
import sys
sys.path.insert(0,'work/analysis-deps');import pefile
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL');print('Read/write opcodes',p.get_data(0x1e1c,4).hex(),p.get_data(0x1e44,4).hex())
s=Path('work/probe_efi_entry.py').read_text().replace("parser.add_argument('--emulate-yield-hint'", "parser.add_argument('--emulate-cycle-counter',action='store_true',help='Model the frozen donor HAL cycle counter using a host-monotonic 5 MHz clock; not physical phone timing')\nparser.add_argument('--emulate-yield-hint'",1)
s=s.replace("if options.emulate_yield_hint and", "if options.emulate_cycle_counter and not options.emulate_yield_hint:parser.error('Counter modeling requires the bounded HAL hint experiment')\nif options.emulate_yield_hint and",1)
s=s.replace('kernel_chunk_progress=[]','kernel_chunk_progress=[]\ncycle_counter_model=dict(enabled=options.emulate_cycle_counter,reads=0,writes=0,frequency_hz=5000000,scope="Host-monotonic offline counter control, not measured phone timing")',1)
needle="        u.hook_add(UC_HOOK_CODE,yield_hint,begin=hint,end=hint)"
code='''
        if options.emulate_cycle_counter:
            from emulated_cycle_counter import EmulatedCycleCounter
            counter=EmulatedCycleCounter()
            for offset,expected in [(0x1e1c,READ_BYTES),(0x1e44,WRITE_BYTES)]:
                assert debug_read(u,hal_base+offset,4).hex()==expected,'HAL counter instruction mismatch'
            def read_cycle_counter(uc,address,size,data):
                value=counter.read32();uc.reg_write(UC_ARM_REG_R0,value)
                cycle_counter_model['reads']+=1;cycle_counter_model['last_read']=hex(value)
                uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
            def write_cycle_counter(uc,address,size,data):
                counter.write32(uc.reg_read(UC_ARM_REG_R0));cycle_counter_model['writes']+=1
                uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
            u.hook_add(UC_HOOK_CODE,read_cycle_counter,begin=hal_base+0x1e1c,end=hal_base+0x1e1c)
            u.hook_add(UC_HOOK_CODE,write_cycle_counter,begin=hal_base+0x1e44,end=hal_base+0x1e44)
'''.replace('READ_BYTES',repr(p.get_data(0x1e1c,4).hex())).replace('WRITE_BYTES',repr(p.get_data(0x1e44,4).hex()))
assert needle in s;s=s.replace(needle,needle+code,1);s=s.replace("out['yield_hint_emulation']=", "out['cycle_counter_model']=cycle_counter_model\nout['yield_hint_emulation']=",1);Path('work/probe_efi_entry.py').write_text(s)
