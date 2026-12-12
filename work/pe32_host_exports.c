#include "../outputs/bootloader/port-src/pe32_arm.h"
int mapper_dll_entry(void *module,unsigned long reason,void *reserved) {
    (void)module; (void)reason; (void)reserved; return 1;
}
__declspec(dllexport) int map_image(const void *s,size_t n,void *d,size_t capacity,
                                   uint32_t address,struct pe32_arm_result *r) {
    return pe32_arm_map(s,n,d,capacity,address,r);
}
