param([string]$Exe = "$PSScriptRoot/../dist/StudioPreview/SeirenEmoteController/SeirenEmoteController.exe",
      [string]$Output = "$PSScriptRoot/../build/studio-benchmark",
      [ValidateRange(1,10)][int]$Runs = 3)
$ErrorActionPreference = 'Stop'
$Exe = (Resolve-Path -LiteralPath $Exe).Path
$Output = [IO.Path]::GetFullPath($Output)
New-Item -ItemType Directory -Force $Output | Out-Null
$oldScale = $env:QT_SCALE_FACTOR
$oldData = $env:LOCALAPPDATA
$profile = Join-Path ([IO.Path]::GetTempPath()) ("SEC-Bench-" + [guid]::NewGuid())
New-Item -ItemType Directory $profile | Out-Null
try {
    $env:LOCALAPPDATA = $profile
    $results = @()
    foreach ($scale in @('1','1.25','1.5','2')) {
        $env:QT_SCALE_FACTOR = $scale
        for ($i=1;$i -le $Runs;$i++) {
            $file = Join-Path $Output "dpi-$scale-run-$i.json"
            if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
            $clock = [Diagnostics.Stopwatch]::StartNew()
            $p = Start-Process -FilePath $Exe -ArgumentList @('--benchmark', ('"' + $file + '"')) -PassThru
            if (!$p.WaitForExit(120000)) { $p.Kill(); throw "Benchmark timed out" }
            if ($p.ExitCode -ne 0 -or !(Test-Path -LiteralPath $file)) { throw "Benchmark failed: $scale / $i" }
            $clock.Stop()
            $r = Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
            $results += [pscustomobject]@{version=$r.version;scale=$scale;run=$i;startup_ms=[math]::Round($r.qml_startup_ms,2);resize_p95_ms=[math]::Round($r.resize_p95_ms,2);resize_max_ms=[math]::Round($r.resize_max_ms,2);process_ms=$clock.ElapsedMilliseconds}
        }
    }
    $results | Export-Csv -NoTypeInformation -Path (Join-Path $Output 'summary.csv')
    $results | Format-Table -AutoSize
} finally {
    $env:QT_SCALE_FACTOR = $oldScale
    $env:LOCALAPPDATA = $oldData
    Remove-Item -LiteralPath $profile -Recurse -Force
}
