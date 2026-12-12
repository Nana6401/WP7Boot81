#ifndef EFI_MEMORY_MAP_H
#define EFI_MEMORY_MAP_H
#include <stddef.h>
#include <stdint.h>
/* ARM32 EFI descriptor wire layout, including explicit 8-byte alignment pad. */
struct efi_memory_descriptor {
    uint32_t type,pad;
    uint64_t physical_start,virtual_start,pages,attributes;
};
#define EFI_MEMORY_MAX_DESCRIPTORS 128
struct efi_memory_map {
    struct efi_memory_descriptor descriptors[EFI_MEMORY_MAX_DESCRIPTORS];
    uint32_t count,key,exited;
};
/* Input must be a validated physical ownership plan, not a PC map or a raw
 * SMEM table. This module never decides that an unknown region is free. */
uint32_t efi_map_init(struct efi_memory_map *,const struct efi_memory_descriptor *,uint32_t count);
uint32_t efi_get_memory_map(const struct efi_memory_map *,uint32_t *bytes,void *buffer,
                          uint32_t *key,uint32_t *descriptor_size,uint32_t *version);
uint32_t efi_map_exit(struct efi_memory_map *,uint32_t key);
/* Supported allocation modes: AnyPages=0, MaxAddress=1, Address=2.
 * Memory types 1..6 are supported. Uses only caller-approved conventional RAM.
 * Splits descriptors and advances the map key; does not zero/map physical RAM.
 */
uint32_t efi_map_allocate_pages(struct efi_memory_map *,uint32_t mode,uint32_t memory_type,
                                uint32_t pages,uint64_t *address);
/* Caller must verify this range belongs to an outstanding allocation, rather
 * than a pre-existing firmware reservation. Does not unmap physical memory. */
uint32_t efi_map_release_pages(struct efi_memory_map *,uint64_t address,uint32_t pages);
#endif
