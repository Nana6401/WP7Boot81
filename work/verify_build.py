from pathlib import Path
import subprocess,json,hashlib,time
root=Path(__file__).resolve().parents[1]
zig=root/'work/toolchain/ziglang/zig.exe'
source=root/'outputs/bootloader/port-src'
stage=root/'work/verification-build';stage.mkdir(exist_ok=True)
records=[]
def run(arguments):
    process=subprocess.run([str(zig),*map(str,arguments)],cwd=root,text=True,capture_output=True)
    records.append(dict(arguments=list(map(str,arguments)),returncode=process.returncode,output=process.stdout+process.stderr))
    if process.returncode:
        print(process.stdout+process.stderr);raise RuntimeError('Build failed')
objects=[]
for name in ['pe32_arm','smem_ram','efi_memory_map','efi_input_queue']:
    obj=stage/f'{name}.o';objects.append(obj)
    run(['cc','-target','arm-freestanding-eabi','-mcpu=cortex_a8','-mthumb','-ffreestanding','-fno-builtin',
         '-Oz','-Wall','-Wextra','-Werror','-c',source/f'{name}.c','-o',obj])
    (source/f'{name}.o').write_bytes(obj.read_bytes())
run(['cc','-target','arm-freestanding-eabi','-mcpu=cortex_a8','-mthumb','-nostdlib',
     '-Wl,-T,work/pe32_mapper.ld','-Wl,-e,pe32_arm_map',*objects,'-o',root/'work/pe32_mapper.elf'])
for name,files,entry in [
    ('pe32_host_minimal.dll',[source/'pe32_arm.c',root/'work/pe32_host_exports.c'],'mapper_dll_entry'),
    ('input_host.dll',[source/'efi_input_queue.c',root/'work/input_host_exports.c'],'input_dll_entry'),
    ('memory_host.dll',[source/'smem_ram.c',source/'efi_memory_map.c',root/'work/memory_host_exports.c'],'memory_dll_entry')]:
    run(['cc','-target','x86_64-windows-gnu','-shared','-nostdlib','-ffreestanding','-fno-builtin',
         '-O2','-Wall','-Wextra','-Werror',*files,f'-Wl,--entry,{entry}','-o',root/'work'/name])
report=dict(passed=True,utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),commands=records,
            objects=[dict(path=str(p.relative_to(root)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in objects])
(root/'outputs/verification/build.json').write_text(json.dumps(report,indent=2))
print('Fresh ARM and host builds plus combined freestanding link: all passed.')
