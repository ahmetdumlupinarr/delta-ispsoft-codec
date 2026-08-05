$ErrorActionPreference = 'SilentlyContinue'

$packageRoot = Split-Path -Parent $PSScriptRoot
$codecPath = Join-Path $packageRoot 'tools\ispsoft_codec.py'
$patchPath = Join-Path $packageRoot 'tools\ispsoft_pou_patch.py'

Write-Host 'ISPSoft Codec Environment Verification'
Write-Host ''

$pythonCommand = Get-Command python
if ($null -eq $pythonCommand) {
    $pythonLauncher = Get-Command py
    if ($null -eq $pythonLauncher) {
        Write-Host '[ERROR] Python not found. Please install Python 3.9+.'
    }
    else {
        Write-Host "[OK] Python launcher: $($pythonLauncher.Source)"
        & $pythonLauncher.Source -3 --version
    }
}
else {
    Write-Host "[OK] Python: $($pythonCommand.Source)"
    & $pythonCommand.Source --version
}

if (Test-Path -LiteralPath $codecPath) {
    Write-Host '[OK] ispsoft_codec.py is present.'
}
else {
    Write-Host '[ERROR] ispsoft_codec.py not found.'
}

if (Test-Path -LiteralPath $patchPath) {
    Write-Host '[OK] ispsoft_pou_patch.py is present.'
}
else {
    Write-Host '[ERROR] ispsoft_pou_patch.py not found.'
}

$ispsoft = Get-CimInstance Win32_Process -Filter "Name='NewISPSoft.exe'"
if ($null -eq $ispsoft) {
    Write-Host '[OK] ISPSoft is closed.'
}
else {
    Write-Host '[WARNING] ISPSoft is currently open. Do not attempt in-place file modifications.'
    $ispsoft | Select-Object ProcessId, Name, ExecutablePath
}

$sevenZipCandidates = @(
    (Join-Path $packageRoot 'vendor\7zip\7z.exe'),
    (Join-Path $env:ProgramFiles '7-Zip\7z.exe'),
    (Join-Path ${env:ProgramFiles(x86)} '7-Zip\7z.exe')
)
$sevenZip = $sevenZipCandidates |
    Where-Object { $_ -and (Test-Path -LiteralPath $_) } |
    Select-Object -First 1

if ($null -eq $sevenZip) {
    Write-Host '[INFO] 7-Zip not found. Standard .isp operations will work, but package build requires 7-Zip.'
}
else {
    Write-Host "[OK] 7-Zip executable: $sevenZip"
}
