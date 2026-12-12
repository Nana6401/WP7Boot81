$ErrorActionPreference = 'Stop'
$logPath = Join-Path $PSScriptRoot 'diagnostic-driver-install.log'
try {
    $principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Administrator PowerShell is required.' }
    $package = Join-Path $PSScriptRoot 'diagnostic-driver'
    $catalog = Join-Path $package 'qcser.cat'
    $driver = Join-Path $package 'serial\amd64\qcusbser.sys'
    foreach ($file in @($catalog,$driver)) {
        $signature = Get-AuthenticodeSignature -LiteralPath $file
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Microsoft Windows Hardware Compatibility Publisher') { throw "Signature verification failed: $file" }
    }
    $devices = @(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like 'USB\VID_05C6&PID_9006&MI_00\*' })
    if ($devices.Count -ne 1) { throw 'Exactly one matching Qualcomm diagnostic interface must be connected.' }
    # Install only the serial INF. Do not install network, modem, Android or storage drivers.
    & "$env:SystemRoot\System32\pnputil.exe" /add-driver (Join-Path $package 'qcser.inf') /install 2>&1 | Out-File -LiteralPath $logPath
    $installExit = $LASTEXITCODE
    if ($installExit -ne 0 -and $installExit -ne 3010) { throw "PnPUtil returned $installExit. See log." }
    Get-PnpDevice -InstanceId $devices[0].InstanceId | Format-List Status,Class,FriendlyName,InstanceId | Out-File -LiteralPath $logPath -Append
    "Installer completed with code $installExit. A restart/reconnect may be required; no firmware was flashed." | Out-File -LiteralPath $logPath -Append
} catch {
    "FAILED: $($_.Exception.Message)" | Out-File -LiteralPath $logPath -Append
    exit 1
}
