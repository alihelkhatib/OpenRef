param(
    [string]$H563Port = "COM17",
    [string]$Fg23Port = "COM10",
    [string]$H563ProbeUid = "004800253235510F37333439",
    [string]$Fg23ProbeUid = "440320878",
    [string]$Fg23PassToken = "{Status:PASS}",
    [int]$TimeoutSeconds = 1900,
    [string]$OutputDirectory = "$PSScriptRoot\..\tmp\h563-fg23-production-run"
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path "$PSScriptRoot\..").Path
$pyocdPython = Join-Path $repoRoot ".venv\Scripts\python.exe"
$pack = Join-Path $repoRoot "tmp\Keil.STM32H5xx_DFP.2.3.1.pack"
$commander = "C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe"

foreach ($path in @($pyocdPython, $pack, $commander)) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Required tool or pack not found: $path"
    }
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$h563Log = Join-Path $OutputDirectory "h563.log"
$fg23Log = Join-Path $OutputDirectory "fg23.log"
$resultFile = Join-Path $OutputDirectory "h563-result.json"

$h563 = [System.IO.Ports.SerialPort]::new($H563Port, 115200, 'None', 8, 'One')
$fg23 = [System.IO.Ports.SerialPort]::new($Fg23Port, 115200, 'None', 8, 'One')
$h563.Open()
$fg23.Open()
$h563.DiscardInBuffer()
$fg23.DiscardInBuffer()

try {
    Start-Process -FilePath $commander `
        -ArgumentList @('device', 'reset', '--serialno', $Fg23ProbeUid) `
        -WindowStyle Hidden | Out-Null
    Start-Process -FilePath $pyocdPython `
        -ArgumentList @('-m', 'pyocd', 'reset', '--pack', $pack, '-t',
                        'stm32h563zitx', '-u', $H563ProbeUid) `
        -WindowStyle Hidden | Out-Null

    $started = [DateTime]::UtcNow
    $deadline = $started.AddSeconds($TimeoutSeconds)
    $nextReport = $started.AddSeconds(60)
    $h563Text = ''
    $fg23Text = ''
    $h563Complete = $false
    $fg23Complete = $false

    while ([DateTime]::UtcNow -lt $deadline) {
        $h563Text += $h563.ReadExisting()
        $fg23Text += $fg23.ReadExisting()
        $h563Complete = $h563Text.Contains('"passed":true}')
        $fg23Complete = $fg23Text.Contains($Fg23PassToken)
        if ($h563Complete -and $fg23Complete) { break }
        if ([DateTime]::UtcNow -ge $nextReport) {
            $elapsed = [int]([DateTime]::UtcNow - $started).TotalSeconds
            Write-Host "OpenRef dual-board test running: $elapsed s"
            $nextReport = $nextReport.AddSeconds(60)
        }
        Start-Sleep -Milliseconds 25
    }

    $h563Text += $h563.ReadExisting()
    $fg23Text += $fg23.ReadExisting()
    [System.IO.File]::WriteAllText($h563Log, $h563Text)
    [System.IO.File]::WriteAllText($fg23Log, $fg23Text)

    $jsonCandidate = $h563Text -split "`r?`n" |
        Where-Object { $_.TrimStart().StartsWith('{"schema":') } |
        Select-Object -Last 1
    $jsonLine = if ($null -eq $jsonCandidate) { '' } else { $jsonCandidate.Trim() }
    if ($jsonLine) {
        try {
            $null = $jsonLine | ConvertFrom-Json
        } catch {
            throw "H563 emitted an incomplete JSON result. Logs: $OutputDirectory"
        }
        [System.IO.File]::WriteAllText($resultFile, $jsonLine + "`n")
    }

    if (-not $h563Complete -or -not $fg23Complete -or -not $jsonLine) {
        throw "Test did not complete (H563=$h563Complete, FG23=$fg23Complete). Logs: $OutputDirectory"
    }
    Write-Host "PASS capture complete: $OutputDirectory"
} finally {
    if ($h563.IsOpen) { $h563.Close() }
    if ($fg23.IsOpen) { $fg23.Close() }
}
