param(
    [string]$NodeAProcessorPort = "COM17",
    [string]$NodeARadioPort = "COM10",
    [string]$NodeBProcessorPort = "COM16",
    [string]$NodeBRadioPort = "COM8",
    [string]$NodeARadioProbe = "440320878",
    [string]$NodeBRadioProbe = "440320955",
    [int]$TimeoutSeconds = 330,
    [int]$ExpectedPackets = 15000,
    [string]$OutputDirectory = ""
)

$ErrorActionPreference = "Stop"
$commander = "C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe"
if (-not (Test-Path -LiteralPath $commander)) {
    throw "Simplicity Commander not found: $commander"
}

if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $stamp = [DateTime]::Now.ToString("yyyyMMdd-HHmmss")
    $OutputDirectory = Join-Path $PSScriptRoot "..\tmp\rf-e2e\run-$stamp"
}
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$OutputDirectory = (Resolve-Path -LiteralPath $OutputDirectory).Path

$portNames = @(
    $NodeAProcessorPort,
    $NodeARadioPort,
    $NodeBProcessorPort,
    $NodeBRadioPort
)
$ports = @{}
$buffers = @{}
foreach ($name in $portNames) {
    if ($ports.ContainsKey($name)) {
        throw "Serial port specified more than once: $name"
    }
    $port = [System.IO.Ports.SerialPort]::new($name, 115200, 'None', 8, 'One')
    $port.ReadTimeout = 50
    $port.Open()
    $port.DiscardInBuffer()
    $ports[$name] = $port
    $buffers[$name] = [System.Text.StringBuilder]::new()
}

try {
    $resetA = Start-Process -FilePath $commander `
        -ArgumentList @('device', 'reset', '--serialno', $NodeARadioProbe) `
        -WindowStyle Hidden -PassThru
    $resetB = Start-Process -FilePath $commander `
        -ArgumentList @('device', 'reset', '--serialno', $NodeBRadioProbe) `
        -WindowStyle Hidden -PassThru
    $resetA.WaitForExit()
    $resetB.WaitForExit()
    if ($resetA.ExitCode -ne 0 -or $resetB.ExitCode -ne 0) {
        throw "Radio reset failed (node A=$($resetA.ExitCode), node B=$($resetB.ExitCode))"
    }

    $started = [DateTime]::UtcNow
    $deadline = $started.AddSeconds($TimeoutSeconds)
    $nextReport = $started.AddSeconds(30)
    $terminalSeenAt = $null
    while ([DateTime]::UtcNow -lt $deadline) {
        foreach ($name in $portNames) {
            [void]$buffers[$name].Append($ports[$name].ReadExisting())
        }

        $nodeAText = $buffers[$NodeAProcessorPort].ToString()
        $nodeBText = $buffers[$NodeBProcessorPort].ToString()
        $aTerminal = $nodeAText.Contains("OPENREF_RF_E2E status=PASS") -or
            $nodeAText.Contains("OPENREF_RF_E2E status=TIMEOUT") -or
            $nodeAText.Contains("OPENREF_RF_E2E status=FAIL")
        $bTerminal = $nodeBText.Contains("OPENREF_RF_E2E status=PASS") -or
            $nodeBText.Contains("OPENREF_RF_E2E status=TIMEOUT") -or
            $nodeBText.Contains("OPENREF_RF_E2E status=FAIL")
        if ($aTerminal -and $bTerminal) {
            if ($null -eq $terminalSeenAt) {
                $terminalSeenAt = [DateTime]::UtcNow
            } elseif (([DateTime]::UtcNow - $terminalSeenAt).TotalSeconds -ge 2) {
                break
            }
        }

        if ([DateTime]::UtcNow -ge $nextReport) {
            $elapsed = [int]([DateTime]::UtcNow - $started).TotalSeconds
            Write-Host "OpenRef four-device RF test running: $elapsed s"
            $nextReport = $nextReport.AddSeconds(30)
        }
        Start-Sleep -Milliseconds 20
    }

    foreach ($name in $portNames) {
        [void]$buffers[$name].Append($ports[$name].ReadExisting())
        $logPath = Join-Path $OutputDirectory "$name.log"
        [System.IO.File]::WriteAllText($logPath, $buffers[$name].ToString())
    }

    $nodeAText = $buffers[$NodeAProcessorPort].ToString()
    $nodeBText = $buffers[$NodeBProcessorPort].ToString()
    $nodeARadioText = $buffers[$NodeARadioPort].ToString()
    $nodeBRadioText = $buffers[$NodeBRadioPort].ToString()
    $passPattern = "OPENREF_RF_E2E status=PASS.*local_sent=$ExpectedPackets.*remote_received=$ExpectedPackets.*remote_corrupt=0.*remote_gaps=0.*spi_malformed=0.*spi_sequence_gaps=0.*tx_overruns=0.*rx_overruns=0.*spi_errors=0.*arm_errors=0"
    $metricsPattern = "OPENREF_RF_E2E_METRICS.*deadline_misses=0.*packet_loss=0"
    $lc3Pattern = "OPENREF_RF_E2E_LC3 decoded=$($ExpectedPackets * 2) errors=0"
    $nodeAPass = $nodeAText -match $passPattern -and
        $nodeAText -match $metricsPattern -and $nodeAText -match $lc3Pattern
    $nodeBPass = $nodeBText -match $passPattern -and
        $nodeBText -match $metricsPattern -and $nodeBText -match $lc3Pattern
    $radioPattern = "openrefNetFinal.*AudioRx:$ExpectedPackets.*AudioTx:$ExpectedPackets.*AudioDrop:0.*Gaps:0.*Duplicates:0.*Stale:0.*Anomalies:0.*ParseFail:0.*ScheduleFail:0.*RxTimestampFail:0.*LocalQ:0.*RemoteQ:0.*LocalOverrun:0.*RemoteOverrun:0.*SpiMalformed:0.*SpiSeqGaps:0.*SpiStartFail:0.*SpiTransferFail:0.*SpiTimeout:0.*Resets:1.*RfTxAbort:0.*RfTxBlocked:0.*RfTxUnderflow:0.*RfCrcDrop:0.*RfFrameError:0.*RfRxFail:0"
    $nodeARadioPass = $nodeARadioText -match $radioPattern
    $nodeBRadioPass = $nodeBRadioText -match $radioPattern
    if (-not $nodeAPass -or -not $nodeBPass -or
        -not $nodeARadioPass -or -not $nodeBRadioPass) {
        throw "Four-device RF test failed (processor A=$nodeAPass, processor B=$nodeBPass, radio A=$nodeARadioPass, radio B=$nodeBRadioPass). Logs: $OutputDirectory"
    }
    Write-Host "PASS: four-device RF test completed. Logs: $OutputDirectory"
} finally {
    foreach ($port in $ports.Values) {
        if ($port.IsOpen) { $port.Close() }
        $port.Dispose()
    }
}
