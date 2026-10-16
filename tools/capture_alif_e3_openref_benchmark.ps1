[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$SerialPort,

    [string]$ArtifactDirectory = "artifacts/local/alif-e3-benchmark-run",

    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]*$')]
    [string]$TargetName = "alif-e3",

    [ValidateRange(31, 60)]
    [int]$TimeoutMinutes = 35,

    [string]$SiliconRevision,
    [string]$FirmwareCommit,
    [string]$MemoryPlacement,
    [string]$ClockConfiguration,
    [string]$CurrentMeasurement,

    [double]$IdleCurrentMa = 0,
    [double]$OneTalkerCurrentMa = 0,
    [double]$SixTalkerCurrentMa = 0
)

$ErrorActionPreference = "Stop"

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$validator = Join-Path $repositoryRoot "tools/validate_audio_benchmark_result.py"
if (-not (Test-Path -LiteralPath $validator)) {
    throw "Benchmark validator not found: $validator"
}

$runDirectory = Join-Path $repositoryRoot $ArtifactDirectory
New-Item -ItemType Directory -Force -Path $runDirectory | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$uartLog = Join-Path $runDirectory "$TargetName-uart-$timestamp.log"
$resultPath = Join-Path $runDirectory "$TargetName-result-$timestamp.json"

# Do not pulse DTR or RTS: some J-Link CDC wiring resets a target when either
# line changes.
$port = [System.IO.Ports.SerialPort]::new(
    $SerialPort, 115200,
    [System.IO.Ports.Parity]::None, 8,
    [System.IO.Ports.StopBits]::One)
$port.Handshake = [System.IO.Ports.Handshake]::None
$port.DtrEnable = $false
$port.RtsEnable = $false
$port.ReadTimeout = 1000
$port.NewLine = "`n"

$writer = $null
$resultLine = $null
$deadline = [DateTime]::UtcNow.AddMinutes($TimeoutMinutes)
try {
    $writer = [System.IO.StreamWriter]::new($uartLog, $false,
        [System.Text.UTF8Encoding]::new($false))
    $port.Open()
    Write-Host "Capturing $SerialPort at 115200 8N1 until $($deadline.ToString('u'))."
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            $line = $port.ReadLine()
        } catch [System.TimeoutException] {
            continue
        }
        $writer.WriteLine($line)
        $writer.Flush()
        Write-Host $line
        if ($line.Contains('"schema":"openref-audio-benchmark-v1"')) {
            $resultLine = $line
            break
        }
    }
} finally {
    if ($null -ne $writer) {
        $writer.Dispose()
    }
    if ($port.IsOpen) {
        $port.Close()
    }
    $port.Dispose()
}

if ($null -eq $resultLine) {
    throw "No benchmark JSON arrived within $TimeoutMinutes minutes. Raw UART: $uartLog"
}

$provenance = @($SiliconRevision, $FirmwareCommit, $MemoryPlacement,
    $ClockConfiguration, $CurrentMeasurement)
$hasTextProvenance = @($provenance | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }).Count -gt 0
$hasCurrentMeasurements = $IdleCurrentMa -ne 0 -or $OneTalkerCurrentMa -ne 0 -or $SixTalkerCurrentMa -ne 0
$hasCompleteProvenance = @($provenance | Where-Object { [string]::IsNullOrWhiteSpace($_) }).Count -eq 0 -and
    $IdleCurrentMa -gt 0 -and $OneTalkerCurrentMa -gt 0 -and $SixTalkerCurrentMa -gt 0
if (($hasTextProvenance -or $hasCurrentMeasurements) -and -not $hasCompleteProvenance) {
    throw "Provide all board/map/current provenance fields together, or omit all of them for a timing-only capture. Raw UART: $uartLog"
}

$resultJson = $resultLine
if ($hasCompleteProvenance) {
    $result = $resultLine | ConvertFrom-Json
    $result | Add-Member -Force -NotePropertyName silicon_revision -NotePropertyValue $SiliconRevision
    $result | Add-Member -Force -NotePropertyName firmware_commit -NotePropertyValue $FirmwareCommit
    $result | Add-Member -Force -NotePropertyName memory_placement -NotePropertyValue $MemoryPlacement
    $result | Add-Member -Force -NotePropertyName clock_configuration -NotePropertyValue $ClockConfiguration
    $result | Add-Member -Force -NotePropertyName current_measurement -NotePropertyValue $CurrentMeasurement
    $result | Add-Member -Force -NotePropertyName idle_current_ma -NotePropertyValue $IdleCurrentMa
    $result | Add-Member -Force -NotePropertyName one_talker_current_ma -NotePropertyValue $OneTalkerCurrentMa
    $result | Add-Member -Force -NotePropertyName six_talker_current_ma -NotePropertyValue $SixTalkerCurrentMa
    $resultJson = $result | ConvertTo-Json -Compress
}

[System.IO.File]::WriteAllText($resultPath, $resultJson + [Environment]::NewLine,
    [System.Text.UTF8Encoding]::new($false))
& python $validator $resultPath
if ($LASTEXITCODE -ne 0) {
    throw "Benchmark result did not meet the OpenRef acceptance gate. Raw UART: $uartLog"
}

Write-Host "Validated result: $resultPath"
Write-Host "Raw UART capture: $uartLog"
