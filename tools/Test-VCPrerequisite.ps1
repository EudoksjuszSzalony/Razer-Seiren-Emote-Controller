# Test the production prerequisite predicate without changing the system runtime.
param([Parameter(Mandatory)][string]$InnoSetupPath)
$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ('SEC-Prerequisite-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $root | Out-Null
$source = Get-Content (Join-Path $PSScriptRoot '../installer/SeirenEmoteController.iss') -Raw
$code = ($source.Substring($source.IndexOf('[Code]')) -split '// Autostart',2)[0]
foreach ($mode in @('Present','Missing')) {
    $testCode = $code
    if ($mode -eq 'Missing') {
        $testCode = $testCode.Replace('SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64','SOFTWARE\SEC-Audit-Nonexistent-7f6a0e')
    }
    $definition = @"
[Setup]
AppName=SEC prerequisite probe
AppVersion=1.0
DefaultDirName={tmp}\SECPrereqProbe
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
Uninstallable=no
CreateAppDir=no
OutputDir=.
OutputBaseFilename=SECPrereq$mode
$testCode
"@
    $iss = Join-Path $root "$mode.iss"
    $definition | Set-Content -Encoding UTF8 $iss
    & $InnoSetupPath /DSystemVCRuntime $iss | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Probe compile failed: $mode" }
    $log = Join-Path $root "$mode.log"
    $process = Start-Process (Join-Path $root "SECPrereq$mode.exe") -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=`"$log`"" -PassThru
    if (!$process.WaitForExit(30000)) { throw "Probe timed out: $mode" }
    if ($mode -eq 'Present' -and $process.ExitCode -ne 0) { throw 'Installed runtime not accepted' }
    if ($mode -eq 'Missing' -and ($process.ExitCode -ne 1 -or !(Select-String -Path $log -Pattern 'InitializeSetup returned False' -Quiet))) { throw 'Missing runtime not rejected' }
    Write-Host "PASS: $mode exit $($process.ExitCode)"
}
Write-Host "Probe logs: $root"
