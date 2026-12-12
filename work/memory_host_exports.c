#include "../outputs/bootloader/port-src/smem_ram.h"
#include "../outputs/bootloader/port-src/efi_memory_map.h"
int memory_dll_entry(void *a,unsigned long b,void *c) { (void)a;(void)b;(void)c;return 1; }
__declspec(dllexport) int capture(const void *a,size_t b,void *c,size_t d) { return smem_ram_capture(a,b,c,d); }
__declspec(dllexport) int parse(const void *a,size_t b,struct smem_ram_inventory *c) { return smem_ram_parse(a,b,c); }
__declspec(dllexport) uint32_t map_init(struct efi_memory_map *a,const struct efi_memory_descriptor *b,uint32_t c) { return efi_map_init(a,b,c); }
__declspec(dllexport) uint32_t get_map(const struct efi_memory_map *a,uint32_t *b,void *c,uint32_t *d,uint32_t *e,uint32_t *f) { return efi_get_memory_map(a,b,c,d,e,f); }
__declspec(dllexport) uint32_t exit_map(struct efi_memory_map *a,uint32_t b) { return efi_map_exit(a,b); }
__declspec(dllexport) uint32_t allocate_pages(struct efi_memory_map *a,uint32_t b,uint32_t c,uint32_t d,uint64_t *e) { return efi_map_allocate_pages(a,b,c,d,e); }
__declspec(dllexport) uint32_t release_pages(struct efi_memory_map *a,uint64_t b,uint32_t c) { return efi_map_release_pages(a,b,c); }
