$ErrorActionPreference = 'SilentlyContinue'

$packageRoot = Split-Path -Parent $PSScriptRoot
$codecPath = Join-Path $packageRoot 'tools\ispsoft_codec.py'
$patchPath = Join-Path $packageRoot 'tools\ispsoft_pou_patch.py'

Write-Host 'ISPSoft Codec ortam kontrolu'
Write-Host ''

$pythonCommand = Get-Command python
if ($null -eq $pythonCommand) {
    $pythonLauncher = Get-Command py
    if ($null -eq $pythonLauncher) {
        Write-Host '[HATA] Python bulunamadi. Python 3.9+ kurun.'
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
    Write-Host '[OK] ispsoft_codec.py mevcut.'
}
else {
    Write-Host '[HATA] ispsoft_codec.py bulunamadi.'
}

if (Test-Path -LiteralPath $patchPath) {
    Write-Host '[OK] ispsoft_pou_patch.py mevcut.'
}
else {
    Write-Host '[HATA] ispsoft_pou_patch.py bulunamadi.'
}

$ispsoft = Get-CimInstance Win32_Process -Filter "Name='NewISPSoft.exe'"
if ($null -eq $ispsoft) {
    Write-Host '[OK] ISPSoft kapali.'
}
else {
    Write-Host '[UYARI] ISPSoft acik. Yerinde dosya degisikligi yapmayin.'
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
    Write-Host '[BILGI] 7-Zip bulunamadi. .isp islemleri calisir; paket build calismaz.'
}
else {
    Write-Host "[OK] 7-Zip: $sevenZip"
}
