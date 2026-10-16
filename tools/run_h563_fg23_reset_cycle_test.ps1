param(
    [string]$H563Port = "COM17",
    [string]$Fg23Port = "COM10",
    [string]$Fg23ProbeUid = "440320878",
    [int]$ResetCycles = 10,
    [int]$CycleIntervalMilliseconds = 2200,
    [int]$FinalTimeoutSeconds = 60,
    [string]$OutputDirectory = "$PSScriptRoot\..\tmp\h563-fg23-reset-cycles"
)

$ErrorActionPreference = "Stop"
$commander = "C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe"
if (-not (Test-Path -LiteralPath $commander)) {
    throw "Simplicity Commander not found: $commander"
}
if ($ResetCycles -lt 1) {
    throw "ResetCycles must be at least 1"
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
    $h563Text = ''
    $fg23Text = ''
    for ($cycle = 1; $cycle -le $ResetCycles; $cycle++) {
        & $commander device reset --serialno $Fg23ProbeUid | Out-Null
        $cycleDeadline = [DateTime]::UtcNow.AddMilliseconds($CycleIntervalMilliseconds)
        while ([DateTime]::UtcNow -lt $cycleDeadline) {
            $h563Text += $h563.ReadExisting()
            $fg23Text += $fg23.ReadExisting()
            Start-Sleep -Milliseconds 25
        }
        Write-Host "Completed FG23 reset cycle $cycle/$ResetCycles"
    }

    $deadline = [DateTime]::UtcNow.AddSeconds($FinalTimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        $h563Text += $h563.ReadExisting()
        $fg23Text += $fg23.ReadExisting()
        if ($h563Text.Contains('"passed":true}') -and
            $fg23Text.Contains('{Status:PASS}')) {
            break
        }
        Start-Sleep -Milliseconds 25
    }
    $h563Text += $h563.ReadExisting()
    $fg23Text += $fg23.ReadExisting()
    [System.IO.File]::WriteAllText($h563Log, $h563Text)
    [System.IO.File]::WriteAllText($fg23Log, $fg23Text)

    $h563Boots = ([regex]::Matches($h563Text, 'OPENREF_H563_PRODUCTION_BOOT')).Count
    $fg23Boots = ([regex]::Matches($fg23Text, '\{\{\(reset\)\}')).Count
    $jsonCandidate = $h563Text -split "`r?`n" |
        Where-Object { $_.TrimStart().StartsWith('{"schema":') } |
        Select-Object -Last 1
    $jsonLine = if ($null -eq $jsonCandidate) { '' } else { $jsonCandidate.Trim() }
    if ($jsonLine) {
        $result = $jsonLine | ConvertFrom-Json
        [System.IO.File]::WriteAllText($resultFile, $jsonLine + "`n")
    }

    if ($h563Boots -lt $ResetCycles -or $fg23Boots -lt $ResetCycles -or
        -not $jsonLine -or $result.passed -ne $true -or
        -not $fg23Text.Contains('{Status:PASS}')) {
        throw "Reset-cycle test failed (H563Boots=$h563Boots, FG23Boots=$fg23Boots). Logs: $OutputDirectory"
    }
    Write-Host "PASS reset cycles: H563Boots=$h563Boots FG23Boots=$fg23Boots"
} finally {
    if ($h563.IsOpen) { $h563.Close() }
    if ($fg23.IsOpen) { $fg23.Close() }
}
