from pathlib import Path
p=Path('outputs/bootloader/port-src/efi_memory_map.c');s=p.read_text().replace('if(type<1||type>6) return UNSUPPORTED;','if((type<1||type>6)&&type!=9&&type!=10) return UNSUPPORTED;').replace('if(d->type>=1&&d->type<=6&&start>=', 'if(((d->type>=1&&d->type<=6)||d->type==9||d->type==10)&&start>=');p.write_text(s)
