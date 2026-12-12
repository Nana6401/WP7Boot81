#ifndef PE32_ARM_H
#define PE32_ARM_H
#include <stdint.h>
#include <stddef.h>
struct pe32_arm_result {
    uint32_t image_size, preferred_base, entry_address;
    uint32_t highlow_count, thumb_mov32_count;
};
enum pe32_arm_status {
    PE32_OK=0, PE32_BAD_HEADER=1, PE32_UNSUPPORTED=2,
    PE32_BOUNDS=3, PE32_BAD_RELOCATION=4
};
/* Maps an ARM EFI application into caller-owned memory. Does not execute it,
 * authenticate it, allocate physical RAM, or supply EFI firmware services.
 * Source and destination must be disjoint. Destination is invalid on failure.
 */
int pe32_arm_map(const void *file, size_t file_size, void *destination,
                 size_t capacity, uint32_t load_address,
                 struct pe32_arm_result *result);
#endif
