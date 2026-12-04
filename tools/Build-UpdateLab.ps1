# Build and sign a local-only candidate in a separate detached worktree.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$LabRoot,
    [Parameter(Mandatory)][string]$PrivateKey
)
$ErrorActionPreference = 'Stop'
$Version = '1.1.1'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$LabRoot = [IO.Path]::GetFullPath($LabRoot)
$PrivateKey = (Resolve-Path -LiteralPath $PrivateKey).Path
$Baseline = Join-Path $LabRoot '1.1.0\SeirenEmoteController_Setup_1.1.0.exe'
if (!(Test-Path -LiteralPath $Baseline -PathType Leaf)) { throw 'Baseline missing' }
$Worktree = Join-Path $LabRoot "source-$Version"
$Bundle = Join-Path $LabRoot $Version
if ((Test-Path -LiteralPath $Worktree) -or (Test-Path -LiteralPath $Bundle)) { throw 'Candidate/worktree already exists; preserve previous build' }
if ($LabRoot.StartsWith($Repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $LabRoot -eq $Repo) { throw 'Lab must be outside repository' }
if ($PrivateKey.StartsWith($Repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $PrivateKey.StartsWith($LabRoot+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Private key must be outside repository and lab' }
foreach ($key in @('support_public.pem','update_public.pem')) {
    if (!(Test-Path -LiteralPath (Join-Path $Repo $key) -PathType Leaf)) { throw "Missing $key" }
}
$Head = (& git -C $Repo rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Cannot determine revision' }
& git -C $Repo worktree add --detach $Worktree $Head
if ($LASTEXITCODE -ne 0) { throw 'Worktree creation failed' }
Push-Location $Worktree
try {
    Set-Content -LiteralPath VERSION -Value $Version -Encoding ascii
    foreach ($key in @('support_public.pem','update_public.pem')) {
        Copy-Item -LiteralPath (Join-Path $Repo $key) -Destination (Join-Path $Worktree $key) -Force
    }
    & powershell -NoProfile -ExecutionPolicy Bypass -File '.\build_windows.ps1'
    if ($LASTEXITCODE -ne 0) { throw 'Candidate build failed' }
    $Setup = Join-Path $Worktree "release\SeirenEmoteController_Setup_$Version.exe"
    & py tools/sign_update.py sign $PrivateKey $Setup
    if ($LASTEXITCODE -ne 0) { throw 'Candidate signing failed' }
    & py -c "import sec_update as u; from pathlib import Path; p=Path('release'); m=u.validate_manifest((p/u.MANIFEST).read_bytes(),(p/u.SIGNATURE).read_bytes(),'1.1.0',expected=u.current_version()); u.verify_file(p/m['asset'],m); print('PASS: signed candidate')"
    if ($LASTEXITCODE -ne 0) { throw 'Candidate verification failed' }
    New-Item -ItemType Directory -Path $Bundle | Out-Null
    foreach ($file in @($Setup,(Join-Path $Worktree 'release\sec-update.json'),(Join-Path $Worktree 'release\sec-update.sig'),(Join-Path $Worktree 'tools\Invoke-UpdateLab.ps1'))) {
        Copy-Item -LiteralPath $file -Destination $Bundle
    }
    "$Head local VERSION=$Version" | Set-Content -LiteralPath (Join-Path $Bundle 'revision.txt')
    Get-ChildItem -LiteralPath $Bundle -File | Get-FileHash -Algorithm SHA256
    Write-Host "LAB ONLY: $Bundle"
    Write-Host 'Never upload this signed test bundle to GitHub Releases.'
} finally { Pop-Location }
