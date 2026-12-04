# Build a self-contained Windows installer with Python 3.12 and Inno Setup 6.
# Run from anywhere: powershell -ExecutionPolicy Bypass -File .\build_windows.ps1
param([switch]$SkipInstaller)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function ExecOrFail([string]$label, [scriptblock]$command) {
    & $command
    if ($LASTEXITCODE -ne 0) { throw "$label failed with exit code $LASTEXITCODE" }
}

ExecOrFail 'Install build dependencies' { py -m pip install -r requirements-openrgb.txt 'pyinstaller>=6.11,<7' }
ExecOrFail 'Generate application icon' { py tools/create_icon.py }
ExecOrFail 'Unit tests' { py -m unittest discover -s tests -v }
# Fail closed: never package a release without the trusted support public key.
if (!(Test-Path 'support_public.pem' -PathType Leaf)) {
    throw 'Missing support_public.pem. Provision the verified USM public key before packaging.'
}
ExecOrFail 'Validate support public key' { py -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric import rsa; k=serialization.load_pem_public_key(Path('support_public.pem').read_bytes()); assert isinstance(k,rsa.RSAPublicKey) and k.key_size==3072" }
$Version = (Get-Content VERSION -Raw).Trim()
if ($Version -notmatch '^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5}) py -m PyInstaller --noconfirm --clean --onedir --windowed --collect-submodules truststore --name SeirenEmoteController --icon build_assets/app.ico --add-data 'emote_manifest.json;.' --add-data 'support_public.pem;.' --add-data 'update_public.pem;.' --add-data 'VERSION;.' seiren_emote_gui.py }

$application = Join-Path $PSScriptRoot 'dist\SeirenEmoteController\SeirenEmoteController.exe'
if (!(Test-Path $application)) { throw "Packaged application missing: $application" }
Write-Host "Packaged application: $application"
ExecOrFail 'Build isolated update helper' { py -m PyInstaller --noconfirm --clean --onefile --windowed --collect-submodules truststore --name SECUpdateHelper --distpath build/update-helper --workpath build/update-work --add-data 'VERSION;.' --add-data 'update_public.pem;.' sec_update_helper.py }
Copy-Item -LiteralPath "build\update-helper\SECUpdateHelper.exe" -Destination "dist\SeirenEmoteController\SECUpdateHelper.exe" -Force

if ($SkipInstaller) { exit 0 }
$inno = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $inno) { throw 'Inno Setup 6 was not found. Install from https://jrsoftware.org/isinfo.php or run -SkipInstaller.' }
New-Item -Path release -ItemType Directory -Force | Out-Null
ExecOrFail 'Inno Setup' { & $inno "/DMyAppVersion=$Version" 'installer\SeirenEmoteController.iss' }
$setup = Get-Item "release\SeirenEmoteController_Setup_$Version.exe"
if (-not $setup) { throw 'Installer .exe was not generated' }
Write-Host "Installer ready: $($setup.FullName)"
) { throw 'Invalid VERSION' }
if (!(Test-Path 'update_public.pem' -PathType Leaf)) { throw 'Missing update_public.pem. Provision the verified update signing public key.' }
ExecOrFail 'Validate update public key' { py -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey; assert isinstance(serialization.load_pem_public_key(Path('update_public.pem').read_bytes()),Ed25519PublicKey)" }
ExecOrFail 'PyInstaller' { py -m PyInstaller --noconfirm --clean --onedir --windowed --collect-submodules truststore --name SeirenEmoteController --icon build_assets/app.ico --add-data 'emote_manifest.json;.' --add-data 'support_public.pem;.' seiren_emote_gui.py }

$application = Join-Path $PSScriptRoot 'dist\SeirenEmoteController\SeirenEmoteController.exe'
if (!(Test-Path $application)) { throw "Packaged application missing: $application" }
Write-Host "Packaged application: $application"

if ($SkipInstaller) { exit 0 }
$inno = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $inno) { throw 'Inno Setup 6 was not found. Install from https://jrsoftware.org/isinfo.php or run -SkipInstaller.' }
New-Item -Path release -ItemType Directory -Force | Out-Null
ExecOrFail 'Inno Setup' { & $inno 'installer\SeirenEmoteController.iss' }
$setup = Get-Item 'release\SeirenEmoteController_Setup_*.exe' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $setup) { throw 'Installer .exe was not generated' }
Write-Host "Installer ready: $($setup.FullName)"
