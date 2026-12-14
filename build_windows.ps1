# Build a self-contained Windows installer with Python 3.12 and Inno Setup 6.
param([switch]$SkipInstaller, [switch]$InstallerOnly, [switch]$Clean, [string]$InnoSetupPath, [string]$PythonExe, [string]$SourceNoticeArchive, [string]$SourceNoticeSha256)
if ($SkipInstaller -and $InstallerOnly) { throw 'Choose either SkipInstaller or InstallerOnly' }
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function ExecOrFail([string]$label, [scriptblock]$command) {
    & $command
    if ($LASTEXITCODE -ne 0) { throw "$label failed with exit code $LASTEXITCODE" }
}

$Version = (Get-Content VERSION -Raw).Trim()
if ($Version -notmatch '^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})$') { throw 'Invalid VERSION' }
# The release workflow keeps its existing entrypoint and artifact names.
# VERSION changes to 2.x only in an explicitly approved release commit.
if ([int]($Version.Split('.')[0]) -ge 2) {
    & (Join-Path $PSScriptRoot 'build_studio.ps1') -Stable -SystemVCRuntime -SourceNoticeArchive $SourceNoticeArchive -SourceNoticeSha256 $SourceNoticeSha256 -SkipInstaller:$SkipInstaller -InstallerOnly:$InstallerOnly -Clean:$Clean -InnoSetupPath $InnoSetupPath -PythonExe $PythonExe
    exit $LASTEXITCODE
}
if (!(Test-Path 'support_public.pem' -PathType Leaf)) { throw 'Missing support_public.pem. Provision the verified USM public key.' }
if (!(Test-Path 'update_public.pem' -PathType Leaf)) { throw 'Missing update_public.pem. Provision the verified update signing public key.' }

$DistRoot = Join-Path $PSScriptRoot 'dist\SeirenEmoteController'
$Stamp = Join-Path $PSScriptRoot 'build\sec-package-stamp.json'

function Get-PackageIdentity {
    foreach ($file in @('SeirenEmoteController.exe','SECUpdateHelper.exe','_internal\VERSION','_internal\support_public.pem','_internal\update_public.pem')) {
        if (!(Test-Path -LiteralPath (Join-Path $DistRoot $file) -PathType Leaf)) { throw "Missing packaged file: $file" }
    }
    if ((Get-Content (Join-Path $DistRoot '_internal\VERSION') -Raw).Trim() -ne $Version) { throw 'Packaged VERSION differs from source' }
    foreach ($key in @('support_public.pem','update_public.pem')) {
        if ((Get-FileHash -LiteralPath (Join-Path $DistRoot "_internal\$key")).Hash -ne (Get-FileHash -LiteralPath $key).Hash) { throw "Packaged $key differs from source" }
    }
    $all = @(Get-ChildItem -LiteralPath $DistRoot -File -Recurse | Sort-Object FullName | ForEach-Object {
        [ordered]@{path=$_.FullName.Substring($DistRoot.Length+1); hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
    })
    return ([ordered]@{version=$Version;files=$all} | ConvertTo-Json -Depth 5 -Compress)
}
if ($InstallerOnly) {
    if (!(Test-Path -LiteralPath $Stamp -PathType Leaf)) { throw 'Package stamp missing; build the EXEs once first' }
    if ((Get-Content -LiteralPath $Stamp -Raw).Trim() -cne (Get-PackageIdentity)) { throw 'Packaged files changed since the full build' }
    Write-Host 'PASS: existing packaged tree verified; skipping Python build'
} else {
    $CleanFlags = @()
    if ($Clean) { $CleanFlags = @('--clean') }
    if (Test-Path -LiteralPath $Stamp) { Remove-Item -LiteralPath $Stamp -Force }
    if (!$PythonExe) {
        $PythonExe = (& py -3.12 -c "import sys; print(sys.executable)")
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 not found; supply -PythonExe with Python 3.12 or 3.13 x64' }
    }
    $PythonExe = (Resolve-Path -LiteralPath $PythonExe).Path
    ExecOrFail 'Verify build interpreter' { & $PythonExe -c "import sys,struct; print(sys.executable,sys.version); assert sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8, 'Expected Python 3.12 or 3.13 x64'" }
ExecOrFail 'Install build dependencies' { & $PythonExe -m pip install --only-binary=hidapi -r requirements-openrgb.txt 'pyinstaller>=6.11,<7' }
ExecOrFail 'Generate application icon' { & $PythonExe tools/create_icon.py }
ExecOrFail 'Unit tests' { & $PythonExe -m unittest discover -s tests -v }

ExecOrFail 'Validate support public key' { & $PythonExe -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric import rsa; k=serialization.load_pem_public_key(Path('support_public.pem').read_bytes()); assert isinstance(k,rsa.RSAPublicKey) and k.key_size==3072" }
ExecOrFail 'Validate update public key' { & $PythonExe -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey; assert isinstance(serialization.load_pem_public_key(Path('update_public.pem').read_bytes()),Ed25519PublicKey)" }
ExecOrFail 'PyInstaller' { & $PythonExe -m PyInstaller --noconfirm @CleanFlags --onedir --windowed --collect-submodules truststore --name SeirenEmoteController --icon build_assets/app.ico --add-data 'emote_manifest.json;.' --add-data 'support_public.pem;.' --add-data 'update_public.pem;.' --add-data 'VERSION;.' seiren_emote_gui.py }
$application = Join-Path $PSScriptRoot 'dist\SeirenEmoteController\SeirenEmoteController.exe'
if (!(Test-Path $application)) { throw "Packaged application missing: $application" }
Write-Host "Packaged application: $application"
ExecOrFail 'Build isolated update helper' { & $PythonExe -m PyInstaller --noconfirm @CleanFlags --onefile --windowed --collect-submodules truststore --name SECUpdateHelper --distpath build/update-helper --workpath build/update-work --add-data 'VERSION;.' --add-data 'update_public.pem;.' sec_update_helper.py }
Copy-Item -LiteralPath 'build\update-helper\SECUpdateHelper.exe' -Destination 'dist\SeirenEmoteController\SECUpdateHelper.exe' -Force

    New-Item -ItemType Directory -Force (Split-Path $Stamp -Parent) | Out-Null
    Get-PackageIdentity | Set-Content -LiteralPath $Stamp -Encoding UTF8
}
if ($SkipInstaller) { exit 0 }
$inno = $InnoSetupPath
if (!$inno) {
$inno = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    (Get-Command ISCC.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if ($inno -and !(Test-Path -LiteralPath $inno -PathType Leaf)) { throw 'Invalid InnoSetupPath' }
if (-not $inno) { throw 'Inno Setup 6 was not found. Install from https://jrsoftware.org/isinfo.php or run -SkipInstaller.' }
New-Item -Path release -ItemType Directory -Force | Out-Null
ExecOrFail 'Inno Setup' { & $inno "/DMyAppVersion=$Version" 'installer\SeirenEmoteController.iss' }
$setup = Get-Item "release\SeirenEmoteController_Setup_$Version.exe"
if (-not $setup) { throw 'Installer .exe was not generated' }
Write-Host "Installer ready: $($setup.FullName)"
