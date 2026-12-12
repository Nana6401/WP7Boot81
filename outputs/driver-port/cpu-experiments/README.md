# CPU and clock/pin experiments

These are offline emulator experiments, not a finished Lumia 800 CPU port. The donor kernel on disk remains unchanged (SHA256 in results.json), and nothing was flashed or installed on the phone.

## What changed

`work/probe_efi_entry.py` now has three opt-in controls:

- `--experiment-skip-cpu-gates`: verifies the original bytes and skips five conditional branches at RVAs 23918a, 23919a, 2391aa, 2391cc and 2391da. CP15 feature IDs are not modified. This explicitly bypasses requirements without supplying the missing implementation. A separate report name and bounded kernel probe are required.
- `--firmware-vfp-access`: enables modeled firmware NSACR permissions for CP10/CP11. An isolated control shows the guest CPACR write reads back zero without this permission, and 00f00000 with it. This models emulator firmware setup rather than spoofing a feature ID.
- `--experiment-local-tlbi`: in guest RAM only, changes the two verified TLB instructions at a6afe and a6b20 from the c8,c3 forms to c8,c7 forms. It is a single-vCPU experiment. Eight instruction controls confirm A8 accepts the replacements and rejects the originals; those tests do not establish translation/coherency correctness. No support for broadcast or coherent page-table walks is implemented.

Thirty isolated compare/branch controls passed with and without bypasses. The full donor chain was rerun for each successive experiment. Baseline kernel-entry evidence still verifies independently.

## Observed progression

1. First three bypasses: UNSUPPORTED_PROCESSOR 5D, reason 3.
2. Five bypasses: 5D, reason 4, from the coprocessor-access check.
3. Firmware VFP permission plus bypasses: invalid instruction at kernel RVA a6afe, `mcr p15,0,r0,c8,c3,2`.
4. Local TLB replacement plus those controls: execution advances to 5D, reason 7, with ID_DFR0 value 00000400.

The latest rejection is the original debug initialization at e3c00: it extracts ID_DFR0[3:0], requires >=4 and branches at e3c12 to 12c008 on failure. The next routine uses CP14 debug operations. Blindly bypassing this check would not implement that debug interface. A deliberate debug-feature downgrade or a compatible debug implementation is the next design task. No conclusion about real Scorpion registers follows from Cortex-A8 emulation.

## Clocks and pins

The original CE clock wrappers were executed with synthetic API traps. UART1DM sends DeviceIoControl 1398 with a 20-byte request containing selector 10 hex (16 decimal); UART2DM uses 11 hex (17 decimal). The caller's selection goes at byte offset 8; its physical frequency meaning remains unidentified.

The original handler was also executed against six explicitly synthetic chipset profiles. It can select local clock programming (internal IDs 54/55 hex) or separate remote-service routines. Those backend operations were stopped before execution. This recovers routing, not the actual runtime chipset profile or a clock implementation.

DALConfig records for device IDs 02000081 and 02000082 were decoded. UART1DM's record contains DMA properties and no GpioCfg. UART2DM has a GpioCfg array; that array must not be reused as UART1DM pin setup. Defaults or earlier boot stages may matter, but that has not been established.

The compiled NT driver now passes 39 synthetic checks, including all incomplete clock/pin/ownership confirmation masks staying disarmed. The complete mask is simulated only in the test fixture; the physical driver still requires a board component to perform and confirm real initialization.

## Reproduce

From the project root, run the workspace Python with the scripts in work/ named like the source snapshots in this folder. For the full latest run, use the previous donor-chain flags plus:

`--experiment-skip-cpu-gates --firmware-vfp-access --experiment-local-tlbi --kernel-instructions 400000 --report-name efi-local-tlbi-experiment.json`

Complete reports are under outputs/bootloader/analysis; compact results and source hashes are in results.json. Reproducing the large probe prints a large JSON report, so redirect its output to a work/ log.
