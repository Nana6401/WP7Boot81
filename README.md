# WP7Boot81

Experimental research toward running **Windows Phone 8.1 on the Nokia Lumia 800 (RM-801)**. The project explores bootloader integration, EFI bridge prototypes, driver behavior and an offline virtual board.

## Current status

The latest verified run reached **7,500,000,000 estimated continuation instructions** and stopped at its target. **735,924 assisted repair instructions are excluded** from that milestone.

- The latest continuation adds native guest fault delivery for one cross-page STMIA store and bounded SLIMbus transmit posting on a disconnected virtual bus. Transmits remain pending; no bus delivery, completion or peer response is supplied.
- The finite host page-fault diagnostic allowance is now 32,768, following review of successful guest fault handling.
- Windows performance-counter UDF handling continues through the native guest exception vector.
- A reboot-safe checkpoint and matching source archive were saved locally.
- A fresh process restored the checkpoint and verified CPU, RAM, clock and device state without executing further guest instructions.
- The run passed the earlier PMIC failure after an experimental virtual-board resource correction and native driver retry.
- A peripheral/RAM overlap was corrected, with an EFI allocation test covering future cold starts.

**Full boot and Lumia 800 hardware compatibility remain unverified.** Instruction counts measure execution, not completion of the port. The successful run includes assisted initialization; an uninterrupted cold boot has not been demonstrated. There is currently no flashable ROM release.

See [STATUS.md](STATUS.md) for verified results, limitations and dependency details.

## Repository contents

| Location | Contents |
| --- | --- |
| [work/](work/) | Emulator support, virtual devices, checkpoint tools, diagnostics and tests |
| [Boot bridge prototypes](outputs/bootloader/port-src/) | PE32, EFI memory, input and SMEM bridge research |
| [Driver prototypes](outputs/driver-port/) | UART, NT UART and CPU experiments |
| [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) | Hashes and byte lengths for copied source files |

Firmware, extracted OS files, device backups, RAM checkpoints, compiled binaries and downloaded toolchains are excluded. Existing component license notices are retained.

## Working with the source

Use **Python 3.12** and the dependencies in [requirements.txt](requirements.txt). Some tools require Windows APIs, compiled host libraries, a C/ARM toolchain or separately obtained firmware and metadata. A source checkout alone cannot recreate the private saved CPU.

These model tests do not require a phone or firmware image:

```powershell
python -m pip install -r requirements.txt
New-Item -ItemType Directory -Force outputs/verification | Out-Null
python work/test_sdc_apps.py
python work/test_qup_controller.py
python work/test_slimbus_clock.py
```

Historical replay scripts require the exact checkpoint and matching source dependencies. Their build-specific assumptions are documented in the source and [STATUS.md](STATUS.md).

## Remaining work

- Reproduce initialization from a cold start without assisted repair.
- Expand and validate the required peripheral models and driver interfaces.
- Validate the boot path and drivers on Lumia 800 hardware.
- Establish full boot before preparing a flashable image.
