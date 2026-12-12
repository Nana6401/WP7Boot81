from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text()
s=s.replace("    image_base,rva=info\n    device_checkpoints.append", "    image_base,checkpoints=info\n    rva=address-image_base\n    if rva not in checkpoints:return\n    device_checkpoints.append")
old="""    for image_base in [0x681000,0x80000000]:
        for rva in checkpoints:
            point=image_base+rva
            u.hook_add(UC_HOOK_CODE,device_checkpoint,(image_base,rva),begin=point,end=point)"""
new="""    for image_base in [0x681000,0x80000000]:
        for first,length in [(0x28f4,0xae0),(0x2e6b0,0x2b0)]:
            u.hook_add(UC_HOOK_BLOCK,device_checkpoint,(image_base,checkpoints),begin=image_base+first,end=image_base+first+length-1)"""
assert old in s;s=s.replace(old,new);p.write_text(s)
