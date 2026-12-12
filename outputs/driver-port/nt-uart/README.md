# Lumia 800 NT UART diagnostic driver: offline milestone

The linked `l800uart.sys` is an experimental ARMNT/native-subsystem WDM transmit-only driver, not a flashable ROM, serial-port replacement, or validated hardware driver. No phone access, driver installation or firmware flashing was performed.

Built against extracted official Microsoft WDK 8 kernel headers and installed Windows SDK 8 / Visual Studio 11 headers, using Zig Clang for ARM COFF compilation and Microsoft ARM linker. Import library names and ordinals come from the actual donor ntoskrnl exports; every imported name is present. This confirms export availability, not runtime compatibility. Automatic vectorization is disabled and the compiler's NEON feature is excluded; floating point is not used by the source.

39 checks execute the linked ARMNT binary in Unicorn with synthetic NT API stubs, including DriverEntry/AddDevice, resource validation across variable-sized full descriptors, disarmed startup, denied user preparation, buffered transmit packing, bounded timeout, explicit recovery, power-down, stop and removal. See compiled-driver-tests.json for the binary hash and ABI metadata. These stubs do not validate real NT synchronization, concurrency, pending IRPs, PnP rollback or electrical behavior.

The driver only maps a translated UART1DM memory resource at 0xA3300000, size 0x100. It starts disarmed. A kernel-mode board component must confirm clocks, pins and exclusive ownership before preparation can probe MR2/SR and allow writes. The confirmation interface is an integration contract, not an implementation of those prerequisites. No INF or signing/deployment package is supplied because a functioning platform bus and board preparation component remain absent.

## Reproduce from the project root

Run `work/build_nt_uart.ps1`, then the workspace Python with `work/test_nt_uart_driver.py`. Dependencies remain in work/analysis-deps and work/wdk8-include. Build requires the installed Microsoft Visual Studio 11 ARM linker. Test/build source snapshots are included here for review; their paths assume the project root.

## Remaining blockers

- The donor kernel reaches UNSUPPORTED_PROCESSOR (0x5D) on the Cortex-A8 emulation profile. The original gates reject specific MMFR2/MMFR3 TLB/coherency capabilities. This is not proof of actual Lumia Scorpion register values. Physical CPU measurements and a correct strategy for missing semantics remain necessary.
- The recovered CE UART hardware selection and MMIO table do not establish clocks, pin mux, power ownership or the precise UART revision on the running phone.
- The WDM wrapper requires actual WP8.1 kernel/platform integration and stress validation. Synthetic fixture success is insufficient for loading it on hardware.
- No os-new.nb containing WP8.1 is ready. The original RainbowMod and full backup remain the recovery baseline.

The user confirmed that the Lumia 800 still boots RainbowMod and is only disconnected.
