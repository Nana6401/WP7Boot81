$ErrorActionPreference='Stop'
$zig=Join-Path $PSScriptRoot 'toolchain/ziglang/zig.exe'
$common=@('-target','thumb-windows-msvc','-mcpu=cortex_a8','-mfpu=vfpv3-d16','-fno-vectorize','-fno-slp-vectorize','-ffreestanding','-fno-builtin','-fno-stack-protector','-fms-extensions','-nostdlib','-nostdinc','-Oz','-Wall','-Wextra','-Werror','-isystem','work/toolchain/ziglang/lib/include')
& $zig cc @common -isystem work/wdk8-include/km -isystem 'C:\Program Files (x86)\Windows Kits\8.0\Include\shared' -isystem 'C:\Program Files (x86)\Microsoft Visual Studio 11.0\VC\include' -c outputs/driver-port/nt-uart/l800_uart_wdm.c -o work/l800_uart_wdm.obj
if($LASTEXITCODE){throw 'wrapper compile failed'}
foreach($unit in @('uartdm_tx','uartdm_mmio')) {
 & $zig cc @common -c "outputs/driver-port/uart/$unit.c" -o "work/${unit}_nt.obj"
 if($LASTEXITCODE){throw "compile failed: $unit"}
}
& 'C:\Users\Nana\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' work/build_donor_import_contract.py
if($LASTEXITCODE){throw 'import verification failed'}
& $zig dlltool -m arm -d work/nt-uart-ntoskrnl.def -l work/nt-uart-ntoskrnl.lib
if($LASTEXITCODE){throw 'import library failed'}
$env:PATH='C:\Program Files (x86)\Microsoft Visual Studio 11.0\VC\bin;C:\Program Files (x86)\Microsoft Visual Studio 11.0\Common7\IDE;'+$env:PATH
& 'C:\Program Files (x86)\Microsoft Visual Studio 11.0\VC\bin\x86_arm\link.exe' /nologo /driver /subsystem:native,6.02 /entry:DriverEntry /machine:ARM /nodefaultlib /out:outputs/driver-port/nt-uart/l800uart.sys work/l800_uart_wdm.obj work/uartdm_tx_nt.obj work/uartdm_mmio_nt.obj work/nt-uart-ntoskrnl.lib
if($LASTEXITCODE){throw 'link failed'}



