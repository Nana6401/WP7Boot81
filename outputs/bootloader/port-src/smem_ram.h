#ifndef SMEM_RAM_H
#define SMEM_RAM_H
#include <stdint.h>
#include <stddef.h>
#define SMEM_RAM_TABLE_BYTES 1816u
#define SMEM_RAM_MAX_PARTITIONS 32u
struct smem_ram_region {
    char name[17];
    uint32_t start,size,attribute,category,domain,type;
    uint32_t apps_candidate; /* Candidate only: never automatic permission to allocate. */
};
struct smem_ram_inventory {
    uint32_t version,count;
    struct smem_ram_region regions[SMEM_RAM_MAX_PARTITIONS];
};
enum smem_ram_status { SMEM_RAM_OK=0,SMEM_RAM_BOUNDS=1,SMEM_RAM_UNAVAILABLE=2,
    SMEM_RAM_UNSTABLE=3,SMEM_RAM_FORMAT=4 };
/* Caller must provide an already mapped, readable SMEM window and private output.
 * Reads SMEM; never writes SMEM or configures memory controllers. The window
 * address/span and table layout must be validated for the actual boot context.
 */
int smem_ram_capture(const volatile void *window,size_t window_size,void *output,size_t capacity);
/* Parses the legacy 32-entry layout from the examined Qualcomm source.
 * Version is reported, not silently certified as supported hardware metadata.
 */
int smem_ram_parse(const void *table,size_t size,struct smem_ram_inventory *inventory);
#endif
