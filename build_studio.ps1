# Build a self-contained Windows installer with Python 3.12 and Inno Setup 6.
param([switch]$Stable, [switch]$SystemVCRuntime, [switch]$SkipInstaller, [switch]$InstallerOnly, [switch]$Clean, [string]$InnoSetupPath, [string]$PythonExe, [string]$SourceNoticeArchive, [string]$SourceNoticeSha256)
if ($SystemVCRuntime -and !$Stable) { throw 'System runtime requires -Stable' }
if ($Stable -and !$SkipInstaller -and !$SystemVCRuntime) { throw 'Stable installer requires -SystemVCRuntime' }
if ($SystemVCRuntime -and (!$SkipInstaller -or $SourceNoticeArchive)) {
    if (!$SourceNoticeArchive -or $SourceNoticeSha256 -notmatch '^[0-9a-fA-F]{64}$') { throw 'Supply source notice archive and SHA-256' }
    if ((Get-FileHash -LiteralPath $SourceNoticeArchive -Algorithm SHA256).Hash -ine $SourceNoticeSha256) { throw 'Source notice archive checksum mismatch' }
}
if ($SkipInstaller -and $InstallerOnly) { throw 'Choose either SkipInstaller or InstallerOnly' }
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function ExecOrFail([string]$label, [scriptblock]$command) {
    & $command
    if ($LASTEXITCODE -ne 0) { throw "$label failed with exit code $LASTEXITCODE" }
}

$Version = (Get-Content VERSION -Raw).Trim()
if ($Version -notmatch '^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})$') { throw 'Invalid VERSION' }
if (!(Test-Path 'support_public.pem' -PathType Leaf)) { throw 'Missing support_public.pem. Provision the verified USM public key.' }
if (!(Test-Path 'update_public.pem' -PathType Leaf)) { throw 'Missing update_public.pem. Provision the verified update signing public key.' }

$BuildNumber = (Get-Content sec2/PREVIEW_BUILD -Raw).Trim()
if ($BuildNumber -notmatch '^[1-9][0-9]*$') { throw 'Invalid preview build' }
if ($Stable -and [int]($Version.Split('.')[0]) -lt 2) { throw 'Stable Studio requires VERSION >= 2.0.0' }
$DisplayVersion = if ($Stable) { $Version } else { "$Version-$BuildNumber" }
$DistPath = if ($Stable) { 'dist' } else { 'dist/StudioPreview' }
$DistRoot = Join-Path $PSScriptRoot "$DistPath/SeirenEmoteController"
$StudioFlags = @('--additional-hooks-dir','tools/pyinstaller_hooks','--exclude-module','PySide6.QtWebEngineCore','--exclude-module','PySide6.QtWebEngineWidgets','--exclude-module','PySide6.QtWebEngineQuick','--exclude-module','PySide6.QtPdf','--exclude-module','PySide6.QtPdfWidgets','--add-data','sec2/ui;sec2/ui','--add-data','sec2/PREVIEW_BUILD;sec2','--hidden-import','PySide6.QtQuick','--hidden-import','PySide6.QtQml','--hidden-import','PySide6.QtSvg','--hidden-import','PySide6.QtQuickControls2')
if ($Stable) {
    New-Item -ItemType Directory -Force build/studio | Out-Null
    Set-Content build/studio/STABLE_BUILD 'stable'
    $StudioFlags += @('--add-data','build/studio/STABLE_BUILD;sec2')
}
$StampName = if ($Stable) { 'studio-stable-package-stamp.json' } else { 'studio-preview-package-stamp.json' }
$Stamp = Join-Path $PSScriptRoot "build/$StampName"

function Get-PackageIdentity {
    foreach ($file in @('SeirenEmoteController.exe','SECUpdateHelper.exe','_internal\VERSION','_internal\support_public.pem','_internal\update_public.pem','_internal\sec2\PREVIEW_BUILD','_internal\sec2\ui\Main.qml','Licenses\build-inventory.json','Licenses\GPL-3.0.txt','Licenses\LGPL-3.0.txt')) {
        if (!(Test-Path -LiteralPath (Join-Path $DistRoot $file) -PathType Leaf)) { throw "Missing packaged file: $file" }
    }
    if ((Get-Content (Join-Path $DistRoot '_internal\VERSION') -Raw).Trim() -ne $Version) { throw 'Packaged VERSION differs from source' }
    if ((Get-Content (Join-Path $DistRoot '_internal/sec2/PREVIEW_BUILD') -Raw).Trim() -ne $BuildNumber) { throw 'Packaged preview build differs from source' }
    $hasStableMarker = Test-Path -LiteralPath (Join-Path $DistRoot '_internal/sec2/STABLE_BUILD') -PathType Leaf
    if ($hasStableMarker -ne [bool]$Stable) { throw 'Incorrect packaged release channel' }
    foreach ($key in @('support_public.pem','update_public.pem')) {
        if ((Get-FileHash -LiteralPath (Join-Path $DistRoot "_internal\$key")).Hash -ne (Get-FileHash -LiteralPath $key).Hash) { throw "Packaged $key differs from source" }
    }
    $all = @(Get-ChildItem -LiteralPath $DistRoot -File -Recurse | Sort-Object FullName | ForEach-Object {
        [ordered]@{path=$_.FullName.Substring($DistRoot.Length+1); hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
    })
    if ($SystemVCRuntime) {
        $runtime = @(Get-ChildItem -LiteralPath $DistRoot -File -Recurse | Where-Object Name -Match '^(msvcp|vcruntime|vccorlib|concrt|vcomp|msvcr|vcamp)\d.*\.dll$')
        if ($runtime.Count) { throw 'Application-local VC runtime found' }
        $notice = Join-Path $DistRoot 'Licenses/source-notice-inventory.json'
        if ($SourceNoticeArchive -and (!(Test-Path $notice) -or (Get-Content $notice -Raw | ConvertFrom-Json).source_archive_sha256 -ine $SourceNoticeSha256)) { throw 'Source notice inventory mismatch' }
    }
    return ([ordered]@{version=$DisplayVersion;system_runtime=[bool]$SystemVCRuntime;source_notice_sha256=$SourceNoticeSha256;files=$all} | ConvertTo-Json -Depth 5 -Compress)
}
if ($InstallerOnly) {
    if (!(Test-Path -LiteralPath $Stamp -PathType Leaf)) { throw 'Package stamp missing; build the EXEs once first' }
    if ((Get-Content -LiteralPath $Stamp -Raw).Trim() -cne (Get-PackageIdentity)) { throw 'Packaged files changed since the full build' }
    Write-Host 'PASS: existing packaged tree verified; skipping Python build'
} else {
    # Avoid rebuilding an onedir tree while its DLLs are mapped by Windows.
    $applicationPath = Join-Path $DistRoot 'SeirenEmoteController.exe'
    $running = @(Get-Process -Name SeirenEmoteController -ErrorAction SilentlyContinue | Where-Object {
        $_.Path -and ([IO.Path]::GetFullPath($_.Path) -ieq [IO.Path]::GetFullPath($applicationPath))
    })
    if ($running.Count -gt 0) {
        throw 'Close the packaged Studio Preview using Exit in the system tray before rebuilding.'
    }
    $CleanFlags = @()
    if ($Clean) { $CleanFlags = @('--clean') }
    if (Test-Path -LiteralPath $Stamp) { Remove-Item -LiteralPath $Stamp -Force }
    if (!$PythonExe) {
        $PythonExe = (& py -3.12 -c "import sys; print(sys.executable)")
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 not found; supply -PythonExe with Python 3.12 or 3.13 x64' }
    }
    $PythonExe = (Resolve-Path -LiteralPath $PythonExe).Path
    ExecOrFail 'Verify build interpreter' { & $PythonExe -c "import sys,struct; print(sys.executable,sys.version); assert sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8, 'Expected Python 3.12 or 3.13 x64'" }
$ConstraintFlags = @()
$StableExtra = @()
if ($Stable -and $Version -eq '2.0.0') {
    $ConstraintFlags = @('-c','requirements-studio-release.txt')
    $StableExtra = @('PySide6-Addons==6.12.1')
    ExecOrFail 'Verify audited stable interpreter' { & $PythonExe -c "import sys; assert sys.version_info[:3]==(3,13,15), 'SEC 2.0.0 audit targets Python 3.13.15'" }
}
ExecOrFail 'Install build dependencies' { & $PythonExe -m pip install --only-binary=hidapi @ConstraintFlags -r requirements-openrgb.txt -r requirements-ui2.txt @StableExtra 'pyinstaller>=6.11,<7' }
ExecOrFail 'Generate application icon' { & $PythonExe tools/create_icon.py }
ExecOrFail 'Unit tests' { & $PythonExe -m unittest discover -s tests -v }

ExecOrFail 'Validate support public key' { & $PythonExe -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric import rsa; k=serialization.load_pem_public_key(Path('support_public.pem').read_bytes()); assert isinstance(k,rsa.RSAPublicKey) and k.key_size==3072" }
ExecOrFail 'Validate update public key' { & $PythonExe -c "from pathlib import Path; from cryptography.hazmat.primitives import serialization; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey; assert isinstance(serialization.load_pem_public_key(Path('update_public.pem').read_bytes()),Ed25519PublicKey)" }
ExecOrFail 'PyInstaller' { & $PythonExe -m PyInstaller --noconfirm @CleanFlags --onedir --windowed --collect-submodules truststore --name SeirenEmoteController --distpath $DistPath --workpath build/studio-work @StudioFlags --icon build_assets/app.ico --add-data 'emote_manifest.json;.' --add-data 'support_public.pem;.' --add-data 'update_public.pem;.' --add-data 'VERSION;.' sec2_preview.py }
$application = Join-Path $DistRoot "SeirenEmoteController.exe"
if (!(Test-Path $application)) { throw "Packaged application missing: $application" }
Write-Host "Packaged application: $application"
# Qt's generic hooks also collect optional plugins independently of QML.
# Remove only known unused plugin/dependency pairs from this newly built tree.
$qtRoot = Join-Path $DistRoot '_internal/PySide6'
foreach ($relative in @(
    'plugins/imageformats/qpdf.dll', 'Qt6Pdf.dll',
    'plugins/platforminputcontexts/qtvirtualkeyboardplugin.dll', 'Qt6VirtualKeyboard.dll',
    'plugins/qmltooling', 'Qt6Quick3DUtils.dll'
)) {
    $path = Join-Path $qtRoot $relative
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}
$unexpected = @(Get-ChildItem -LiteralPath $DistRoot -Recurse -File | Where-Object {
    $_.Name -match '^(Qt6(WebEngine|Pdf|VirtualKeyboard|Quick3D)|QtWebEngineProcess|QtWebEngine.*\.pyd)'
})
if ($unexpected.Count) { throw "Unexpected Qt modules: $($unexpected.Name -join ', ')" }
if ($SystemVCRuntime) {
    ExecOrFail 'Build updater with system VC runtime' { & $PythonExe -m PyInstaller --noconfirm @CleanFlags --distpath build/update-helper --workpath build/update-work tools/SECUpdateHelper-system-runtime.spec }
} else {
    ExecOrFail 'Build isolated update helper' { & $PythonExe -m PyInstaller --noconfirm @CleanFlags --onefile --windowed --collect-submodules truststore --name SECUpdateHelper --distpath build/update-helper --workpath build/update-work --add-data 'VERSION;.' --add-data 'update_public.pem;.' sec_update_helper.py }
}
Copy-Item -LiteralPath 'build\update-helper\SECUpdateHelper.exe' -Destination "$DistRoot/SECUpdateHelper.exe" -Force

    if ($SystemVCRuntime) { ExecOrFail 'Remove app-local VC runtime' { & $PythonExe tools/vc_runtime_policy.py $DistRoot } }
    ExecOrFail 'Collect third-party notices' { & $PythonExe tools/collect_studio_notices.py $DistRoot }
    if ($Stable -and $Version -eq '2.0.0') { ExecOrFail 'Verify audited native payload' { & $PythonExe tools/verify_audited_payload.py (Join-Path $DistRoot 'Licenses/build-inventory.json') } }
    New-Item -ItemType Directory -Force (Split-Path $Stamp -Parent) | Out-Null
    if ($SystemVCRuntime -and $SourceNoticeArchive) {
        ExecOrFail 'Collect source notices' { & $PythonExe tools/collect_source_notices.py $DistRoot $SourceNoticeArchive $SourceNoticeSha256 }
    }
    if (!$SystemVCRuntime -or $SourceNoticeArchive) { Get-PackageIdentity | Set-Content -LiteralPath $Stamp -Encoding UTF8 }
}
$smokeLogs = Join-Path $PSScriptRoot 'build/studio-smoke-logs'
New-Item -ItemType Directory -Force $smokeLogs | Out-Null
foreach ($platform in @('windows','offscreen')) {
foreach ($scale in @('1','1.25','1.5','2')) {
    $previousScale = $env:QT_SCALE_FACTOR
    $previousLog = $env:SEC2_SMOKE_LOG
    $previousPlatform = $env:QT_QPA_PLATFORM
    try {
        $env:QT_SCALE_FACTOR = $scale
        $env:QT_QPA_PLATFORM = $platform
        $env:SEC2_SMOKE_LOG = Join-Path $smokeLogs "$platform-dpi-$scale.log"
        if (Test-Path -LiteralPath $env:SEC2_SMOKE_LOG) { Remove-Item -LiteralPath $env:SEC2_SMOKE_LOG -Force }
        $proc = Start-Process -FilePath (Join-Path $DistRoot 'SeirenEmoteController.exe') -ArgumentList '--smoke' -PassThru
        if (!$proc.WaitForExit(120000)) { $proc.Kill(); throw "Packaged smoke timeout at DPI $scale" }
        if (Test-Path -LiteralPath $env:SEC2_SMOKE_LOG) { Get-Content -LiteralPath $env:SEC2_SMOKE_LOG | Write-Host }
        if ($proc.ExitCode -ne 0) { throw "Packaged smoke failed at DPI $scale ($($proc.ExitCode))" }
        Write-Host "PASS: frozen smoke $platform DPI $scale"
    } finally {
        $env:QT_SCALE_FACTOR = $previousScale
        $env:SEC2_SMOKE_LOG = $previousLog
        $env:QT_QPA_PLATFORM = $previousPlatform
    }
}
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
if ($Stable) {
    ExecOrFail 'Inno Setup' { & $inno "/DMyAppVersion=$Version" /DSystemVCRuntime 'installer/SeirenEmoteController.iss' }
    $setup = Get-Item "release/SeirenEmoteController_Setup_$Version.exe"
} else {
    ExecOrFail 'Inno Setup preview' { & $inno "/DMyAppVersion=$DisplayVersion" 'installer/StudioPreview.iss' }
    $setup = Get-Item "release/SeirenEmoteController_StudioPreview_$DisplayVersion.exe"
}
if (-not $setup) { throw 'Installer .exe was not generated' }
Write-Host "Installer ready: $($setup.FullName)"
