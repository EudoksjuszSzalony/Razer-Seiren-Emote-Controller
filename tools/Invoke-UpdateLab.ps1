# Run on a disposable Windows VM only. Uses the existing installed helper.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][switch]$DisposableVM,
    [string]$InstallRoot = "$env:LOCALAPPDATA\Programs\SeirenEmoteController",
    [switch]$Tamper
)
$ErrorActionPreference = 'Stop'
if (!$DisposableVM) { throw 'Use an isolated VM snapshot, not production' }
$Root = (Resolve-Path -LiteralPath $InstallRoot).Path
$VersionFile = Join-Path $Root '_internal\VERSION'
$Before = (Get-Content -LiteralPath $VersionFile -Raw).Trim()
if ($Before -ne '1.1.0') { throw "Expected installed baseline 1.1.0; found $Before" }
$Exe = Join-Path $Root 'SeirenEmoteController.exe'
$Helper = Join-Path $Root 'SECUpdateHelper.exe'
foreach ($file in @($Exe,$Helper,(Join-Path $Root 'unins000.exe'))) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
}
$Manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'sec-update.json') -Raw | ConvertFrom-Json
$Target = [string]$Manifest.version
if ($Target -ne '1.1.1') { throw 'Unexpected lab version' }
$Name = "SeirenEmoteController_Setup_$Target.exe"
if ($Manifest.asset -cne $Name) { throw 'Unexpected installer name' }
$Setup = Join-Path $PSScriptRoot $Name
if ((Get-FileHash -LiteralPath $Setup -Algorithm SHA256).Hash -ine $Manifest.sha256) { throw 'Candidate transfer hash mismatch' }
$Running = @(Get-Process -Name SeirenEmoteController -ErrorAction SilentlyContinue)
if ($Running.Count -ne 1 -or $Running[0].Path -ine $Exe) { throw 'Start exactly one installed SEC instance; close support window and other instances' }
$AppPid = $Running[0].Id
$Stage = Join-Path $env:TEMP ("SEC-update-lab-"+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $Stage | Out-Null
foreach ($file in @($Setup,$Helper,(Join-Path $PSScriptRoot 'sec-update.json'),(Join-Path $PSScriptRoot 'sec-update.sig'))) {
    Copy-Item -LiteralPath $file -Destination $Stage
}
if ($Tamper) {
    $stream = [IO.File]::Open((Join-Path $Stage $Name),[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite)
    try {
        $stream.Position = $stream.Length-1
        $byte = $stream.ReadByte()
        $stream.Position = $stream.Length-1
        $stream.WriteByte([byte]($byte -bxor 1))
    } finally { $stream.Dispose() }
}
Write-Host "Stage: $Stage"
Write-Host 'Exit SEC normally via tray Exit within 60 seconds; do not kill the process.'
$Arguments = ('{0} "{1}" --restart' -f $AppPid,$Root)
$proc = Start-Process -FilePath (Join-Path $Stage 'SECUpdateHelper.exe') -ArgumentList $Arguments -WorkingDirectory $Stage -PassThru
$proc.WaitForExit()
$After = (Get-Content -LiteralPath $VersionFile -Raw).Trim()
Write-Host "Helper exit: $($proc.ExitCode); version before: $Before; after: $After"
if ($Tamper) {
    if ($proc.ExitCode -eq 0 -or $After -ne $Before) { throw 'FAIL: tampered candidate was not safely rejected' }
    Write-Host 'PASS: update failed and installed VERSION unchanged; inspect cause before marking integrity test passed'
} else {
    if ($proc.ExitCode -ne 0 -or $After -ne $Target) { throw 'FAIL: update did not install expected version' }
    Start-Sleep -Seconds 3
    $Restarted = @(Get-Process -Name SeirenEmoteController -ErrorAction SilentlyContinue | Where-Object { $_.Path -ieq $Exe })
    if ($Restarted.Count -ne 1) { throw 'Version updated but restart not verified' }
    Write-Host 'PASS: helper completed and updated SEC process is running'
}
