from pathlib import Path
import json,hashlib
root=Path.cwd();out=root/'outputs/driver-port'
(out/'CONTINUATION-RESULTS.md').write_text('''# Driver-port continuation — 2026-11-13

This phase identified the kernel's first reported failure and added a mapped-MMIO UART component. It did not produce a loadable NT driver or establish physical Lumia compatibility.

## Kernel stop decoded

The earlier 0xDEFE debugger trap was reached while reporting a real bugcheck. Instrumentation now stops at the original exported KeBugCheckEx entry before its prologue and records ARM argument registers and stack.

Observed on the Cortex-A8 emulator:

    KeBugCheckEx(0x5D, 2, 0x01202000, 0x00000011, 0)

0x5D is UNSUPPORTED_PROCESSOR. The two feature-register values come directly from donor instructions reading ID_MMFR2 and ID_MMFR3. The Microsoft bugcheck documentation does not define these ARM-specific arguments; their relationship to those registers was recovered from this donor's code.

The original kernel branches to this bugcheck path when any of these checks fail:

| Donor branch RVA | Feature field | Required minimum |
|---|---|---:|
| 0x23918a | ID_MMFR2[19:16], unified TLB maintenance | 3 |
| 0x23919a | ID_MMFR3[15:12], maintenance broadcast | 2 |
| 0x2391aa | ID_MMFR3[23:20], coherent translation-table walk | 1 |

An isolated test executes the actual donor instructions on three CPU models, without changing the feature registers or patching the kernel. Cortex-A8 fails, Cortex-A9 fails the coherent-walk requirement, and Cortex-A15 passes these three gates. A full A15-control run fails earlier in Boot Manager with BlInitializeLibrary 0xc0000245 and a null read; it is not an alternative successful boot profile.

This does not measure or classify the actual Lumia Scorpion CPU. A physical feature-register inventory, or authoritative model-specific documentation, is still needed before designing a fallback for that CPU. Clearing the comparison branches would not supply the missing TLB/cache/coherency behavior. This is a substantial architectural planning boundary before native driver loading can be established.

Evidence: cpu-feature-gates.json, cpu-bugcheck-verification.json, ../bootloader/analysis/efi-kernel-debug-probe.json and efi-kernel-a15-control.json. The debugger stop and processor checks remain intact.

## UART hardware configuration recovered

Static traversal of COM_Init and directly reachable helpers found the DAL factory dependency (DALSys.dll, _DALSYS_Init), the DeviceArrayIndex / EnableDMA registry inputs and the two named UART1DM/UART2DM clock-selection imports.

The registry selects DeviceArrayIndex 0. Executing the original private helper at UART RVA 0x55e0 in an isolated ARM fixture returns:

    selector 0x02000081, auxiliary values 0x6f and 0x70

The auxiliary values are not yet labelled physical IRQs; that interpretation requires the consuming DAL path to be recovered. Index 18 is rejected by the original helper. The static traversal does not resolve indirect DAL calls and does not prove hardware initialization completes.

The DALSYSDRIVERS.dll hardware mapping table contains distinct entries:

| Table record RVA | Resource name | Physical-address field | Window-size field |
|---|---|---|---|
| 0x8060 | UART1DM | 0xA3300000 | 0x100 |
| 0x8048 | UART2DM | 0xA3200000 | 0x100 |
| 0x85b8 | UART1 (legacy) | 0xACA00000 | 0x100 |
| 0x85d0 | UART2 (legacy) | 0xACB00000 | 0x100 |

These are ROM-derived records, not live hardware reads. The parser saves pointer cross-references and raw surrounding words in uart/dal-hwio-table-candidates.json. The original helper results are in uart/legacy-device-selector.json. The new profile header records the UART1DM candidate without automatically using it. UARTDM register revision, clocks, pin mux and ownership still need confirmation before phone access.

## Compiled mapped-MMIO adapter

uart/uartdm_mmio.c and uartdm_mmio.h bind the existing transmit core to a caller-supplied mapped register bank. They validate pointer alignment, supported window size and address overflow, and use ordered volatile 32-bit access with ARM DMB barriers. The binder does not map any physical memory and does not initialize clocks or pins. Its caller must provide an exclusively owned, uncached, already configured matching UARTDM port.

The firmware-independent C component compiles to a freestanding Cortex-A8/Thumb object and links with the transmit core. It is not a DriverEntry implementation, a PnP resource mapper or an NT .sys package.

Tests passed:

    python work/test_uart_core.py
    python work/test_uart_mmio_binding.py
    python work/test_arm_uart_core.py
    python work/run_uart_device_selector.py
    python work/test_original_cpu_gates.py
    python work/verify_cpu_bugcheck.py

The actual ARM test now executes both the transmit routine and its compiled native MMIO callbacks/barriers on a synthetic register bank. Host tests reject bad mappings and verify transmit behavior. Existing kernel-entry evidence remains separate from the bounded kernel probe.

## Next work

First establish the actual Scorpion memory-model feature contract and whether a kernel/HAL software fallback is required. In parallel, follow the recovered UART selector through the DAL initialization path to confirm register layout, clock enable and pin configuration. Only then attach this core to a correctly defined NT resource/lifecycle interface. The current state does not justify guessing physical resources or claiming native NT driver compatibility.

The phone, installed drivers and firmware were untouched.

## Primary references

- [Microsoft bugcheck 0x5D](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/bug-check-0x5d--unsupported-processor).
- [Arm Cortex-A5 memory-model register descriptions](https://documentation-service.arm.com/static/5e8e29f088295d1e18d37ff1).
- [Arm coherent-walk field](https://support.arm.com/documentation/ddi0433/c/system-control/register-descriptions/memory-model-features-register-3?lang=en).
- [Microsoft ARM ABI](https://learn.microsoft.com/en-us/cpp/build/overview-of-arm-abi-conventions).
''',encoding='utf-8')
p=out/'PORTING-ROUTE.md';s=p.read_text();s=s.replace('# Driver porting route', '# Driver porting route',1);s+='\n\nLater investigation: see CONTINUATION-RESULTS.md for the decoded CPU bugcheck, recovered UART resources and compiled MMIO binder.\n';p.write_text(s,encoding='utf-8')
manifest={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'uart').iterdir() if p.is_file() and p.name!='source-and-build-hashes.json'}
(out/'uart/source-and-build-hashes.json').write_text(json.dumps(manifest,indent=2))
for name in ['probe_efi_entry.py','armv7_mmu.py','arm32_runtime_map.py']:
 (root/'outputs/bootloader/emulator'/name).write_bytes((root/'work'/name).read_bytes())
manifest=[dict(file=name,sha256=hashlib.sha256((root/'work'/name).read_bytes()).hexdigest()) for name in ['probe_efi_entry.py','armv7_mmu.py','arm32_runtime_map.py']]
(root/'outputs/bootloader/emulator/source-manifest.json').write_text(json.dumps(manifest,indent=2))
print('Saved continued driver work and architectural blocker evidence.')
