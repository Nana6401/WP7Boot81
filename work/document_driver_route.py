from pathlib import Path
import json,hashlib
root=Path.cwd();out=root/'outputs/driver-port'
(out/'PORTING-ROUTE.md').write_text('''# Driver porting route — 2026-11-13

Use a source-informed rewrite of the operating-system interface, while reusing or recovering the hardware algorithm. Both images contain ARM code already: instruction translation does not solve the CE-to-NT driver contract change.

## Evidence from the actual binaries

The generated driver-abi-inventory.json records hashes, imports, exports, entry points and PE subsystem values.

| Component | Lumia 800 WP7 | Lumia 520 WP8.1 |
|---|---|---|
| UART | CE subsystem 9, COM_Init/Open/Read/Write/IOControl exports; 37 COREDLL and 4 clkregim imports | Native subsystem 1; 59 ntoskrnl, 2 HAL and 4 WDFLDR imports |
| SD host/bus | msm7x00_sdhc.dll exports SHC_Init/Open/IOControl; depends on COREDLL, PMIC, clock, SDBus, SMEM and memory services | SDBUS.SYS imports 145 ntoskrnl and 5 HAL functions |
| GPIO | GIO_Init/Open/IOControl CE exports; COREDLL/CEDDK/qcomv1_hw dependencies | Native NT driver with ntoskrnl/WDFLDR dependencies |

This is evidence for rewriting the lifecycle, resource mapping, synchronization, interrupts, power and I/O interfaces rather than relinking the CE DLL or replacing import names. Isolated hardware routines may be retained after their assumptions are understood. Decompiled output is a reference; it does not reconstruct all original types, ownership rules or board configuration automatically.

The serial registry describes a UART1DM device using qualcomm_uart.dll and DeviceArrayIndex 0. The legacy SD registry identifies SHC and multiple slot/DMA settings. Registry excerpts and file provenance are in legacy-device-registry.json.

## First implemented component

uart/uartdm_tx.c and uartdm_tx.h implement a bounded, allocation-free UARTDM-v1 transmit core, following the register sequence in the locally inspected Code Aurora LK uart_dm.c / uart_dm.h. Their source license is preserved.

The core accepts ordered MMIO callbacks and a caller-supplied mapped port; it has no hardcoded physical address. It waits for an idle FIFO or transmit-complete indication, programs the byte count, clears TX-ready status, packs bytes into four-byte FIFO words, and reports bytes enqueued. It does not silently alter newline characters. A single poll budget bounds the complete transfer. A partial timeout reports accepted bytes; the caller must recover/reset the transaction before retrying.

This is the hardware-core part of a potential early diagnostic UART driver, not a complete NT serial driver, KD transport, or a loadable .sys. It does not initialize clocks, PMICs, pin mux, interrupts, DMA or baud rate. It requires an already configured and exclusively owned matching UARTDM-v1 port.

The exact Lumia UARTDM register revision and physical resource binding are not yet confirmed. The inspected LK msm7x30 target actually selects the legacy uart.c implementation; its 0xACA00000 legacy UART base must not simply be assigned to this UARTDM core. The LK README reports Lumia 710 testing, not Lumia 800 validation. The registry's UART1DM label is useful evidence, but does not establish the entire register layout.

## Compilation and validation

The core compiles with warnings treated as errors to a Cortex-A8/Thumb freestanding object and links into a standalone ARM ELF. A no-CRT Windows DLL enables host callback tests. uart/uartdm_tx.o is an object file, not a driver package.

    python work/test_uart_core.py
    python work/test_arm_uart_core.py

Host tests cover binary packing, final partial words, interrupt-ready fallback, bounded polling, timeout before any writes, partial-transfer accounting, zero length and invalid/oversized requests. The ARM test executes the actual compiled routine, exercises its AAPCS32 callback ABI and fifth stack argument, and verifies the register write sequence. Reports are uart/host-tests.json and uart/arm-tests.json. These tests establish software behavior with synthetic MMIO, not physical serial output.

## Kernel bring-up evidence

The new bounded kernel probe executed beyond the validated entry and stopped at virtual 0x80c3d51c in that run, kernel RVA 0x2151c. Its donor bytes are FE DE 70 47: the Thumb 0xDEFE debugger breakpoint followed by bx lr. The emulator reports it as an invalid instruction. There was no invalid-memory access before this stop.

This is not evidence of a missing device driver or bad RAM. The next kernel investigation is to capture the debugger/exception status and determine whether the breakpoint is an initial debug event, a reported error or a fatal stop. It has not been skipped or patched. Probe evidence is ../bootloader/analysis/efi-kernel-driver-probe.json; driver-run entry bytes are isolated in kernel-driver-entry-evidence so the earlier kernel-entry verification is preserved.

## Next concrete work

1. Recover the UART hardware-selection/configuration path from the WP7 PDD and clock services, confirming the exact register variant and board ownership before assigning MMIO resources.
2. Define the NT attachment layer against the donor's actual interfaces and available matching WDK headers/libraries. Use explicit resource mapping and correct I/O, cancellation, power and synchronization semantics; do not manufacture NT structures from guessed offsets.
3. Resolve the early kernel breakpoint and identify the first HAL/platform dependency. Interrupt controller, timer and platform-description work may be boot blockers before an ordinary PnP UART driver can load.
4. After that foundation, prioritize storage, then diagnostic I/O/display and other peripherals according to observed dependencies. Storage cannot use the CE SHC DLL directly; it also depends on clocks, power and DMA behavior.

The work remains offline. No physical phone driver was installed or flashed, and no complete Lumia 800 NT driver is claimed.

## Primary references

- [Microsoft CE XXX_Init / stream-driver contract](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms923697(v=msdn.10)).
- [Microsoft NT driver entry and dispatch requirements](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/driver-entry-points-in-driver-objects).
- [WDM and WDF responsibilities](https://learn.microsoft.com/en-us/windows-hardware/drivers/wdf/differences-between-wdm-and-kmdf).
- [Microsoft DbgBreakPoint](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/wdm/nf-wdm-dbgbreakpoint) and [ReactOS ARM breakpoint encoding](https://doxygen.reactos.org/da/dc5/ntoskrnl_2include_2internal_2arm_2ke_8h.html).
''')
manifest={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'uart').iterdir() if p.is_file()}
(out/'uart/source-and-build-hashes.json').write_text(json.dumps(manifest,indent=2))
print('Saved ABI inventory, driver route, compiled UART core and verification evidence.')
