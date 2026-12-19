param(
    [string]$ProjectRoot = "$env:USERPROFILE\SimplicityStudio\v6_workspace\rail_soc_railtest",
    [string]$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path,
    [switch]$InstallAppShim,
    [switch]$EnableAutoTx,
    [switch]$EnableAutoRx,
    [switch]$EnableAutoRole,
    [switch]$EnableNetwork,
    [ValidateRange(1, 6)]
    [int]$NetworkNodeId = 1,
    [ValidateRange(1, 63)]
    [int]$NetworkMemberMask = 15,
    [switch]$EnableLc3Benchmark,
    [string]$Lc3Root = "",
    [switch]$EnableWatchdog,
    [switch]$EnableHardwareWatchdog,
    [uint32]$WatchdogTestHangAfterFeeds = 0,
    [string]$WatchdogHangMarker = "",
    [string]$WatchdogBootMarker = "",
    [switch]$EnablePersistentBootState,
    [switch]$EnablePersistentDeviceRecord,
    [switch]$EnableAudioLink,
    [switch]$EnableAudioProtocolTest,
    [switch]$EnableAudioProtocolRequestTest,
    [switch]$EnableAudioRequestStallTest,
    [switch]$EnableAudioDataFaultTest,
    [switch]$EnableAudioDmaFailureTest,
    [switch]$EnableAudioQueuePressureTest,
    [switch]$EnableSpiWireTest,
    [ValidateRange(100000, 20000000)]
    [int]$SpiWireTestBitRate = 8000000,
    [ValidateRange(1, 10000000)]
    [int]$SpiWireTestTransfers = 1000,
    [ValidateRange(1, 10000000)]
    [int]$AudioProtocolTestTransfers = 1000,
    [string]$EmlibSourceRoot = "",
    [switch]$EnableGpioMarkers,
    [string]$BuildMarker = "",
    [string]$QueueMarker = "",
    [string]$StartMarker = "",
    [string]$DoneMarker = ""
)

$ErrorActionPreference = "Stop"

function Convert-OpenRefGpioMarker {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Marker
    )

    $normalized = $Marker.Trim().ToUpperInvariant()
    if ($normalized -notmatch "^P?([A-Z])(\d{1,2})$") {
        throw "Invalid GPIO marker '$Marker'. Use labels like B0, PB3, or A5."
    }

    $pin = [int]$Matches[2]
    if ($pin -lt 0 -or $pin -gt 15) {
        throw "Invalid GPIO marker '$Marker'. Pin must be in the range 0-15."
    }

    return @{
        Port = $Matches[1]
        Pin = $pin
    }
}

function Add-OpenRefGpioMarkerDefinitions {
    param(
        [string[]]$Definitions,
        [string]$Label,
        [string]$Marker
    )

    if ([string]::IsNullOrWhiteSpace($Marker)) {
        return $Definitions
    }

    $gpio = Convert-OpenRefGpioMarker -Marker $Marker
    $Definitions += "OPENREF_GPIO_$($Label)_PORT=gpioPort$($gpio.Port)"
    $Definitions += "OPENREF_GPIO_$($Label)_PIN=$($gpio.Pin)"
    return $Definitions
}

$projectRootPath = Resolve-Path $ProjectRoot
$repoRootPath = Resolve-Path $RepoRoot
$overlayRoot = Join-Path $projectRootPath "openref"
$overlayCommon = Join-Path $overlayRoot "common"
$overlayFg23 = Join-Path $overlayRoot "fg23"
$cmakeOverlay = Join-Path $projectRootPath "cmake_gcc\rail_soc_railtest_project.cmake"

New-Item -ItemType Directory -Force -Path $overlayCommon | Out-Null
New-Item -ItemType Directory -Force -Path $overlayFg23 | Out-Null

Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_proto0_packet.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_proto0_packet.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_radio.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_network.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_network.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_network_packet.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_network_packet.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_security.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_security.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_boot_counter.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_boot_counter.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_audio_link.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_audio_link.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_audio_transport.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_audio_transport.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\system\common\openref_watchdog_gate.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\system\common\openref_watchdog_gate.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_secure_network_packet.h") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\common\openref_secure_network_packet.c") -Destination $overlayCommon
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_packet_pair.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_packet_pair.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_app.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_app.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_network_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_network_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_lc3_benchmark.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_lc3_benchmark.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_security_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_security_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_boot_counter_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_boot_counter_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_link_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_link_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_link_fg23_sdk.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_link_fg23_sdk.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_protocol_test_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_audio_protocol_test_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_spi_wire_test_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_spi_wire_test_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_watchdog_fg23.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_watchdog_fg23.c") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_watchdog_fg23_sdk.h") -Destination $overlayFg23
Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\openref_watchdog_fg23_sdk.c") -Destination $overlayFg23

if ($EnablePersistentBootState) {
    foreach ($file in @("openref_boot_policy.h", "openref_boot_policy.c", "openref_boot_state_store.h", "openref_boot_state_store.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\system\common\$file") -Destination $overlayCommon
    }
    foreach ($file in @("openref_boot_state_store_fg23.h", "openref_boot_state_store_fg23.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\$file") -Destination $overlayFg23
    }
}

if ($EnablePersistentDeviceRecord) {
    foreach ($file in @("openref_device_lifecycle.h", "openref_device_lifecycle.c", "openref_device_record_store.h", "openref_device_record_store.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\system\common\$file") -Destination $overlayCommon
    }
    foreach ($file in @("openref_device_record_store_fg23.h", "openref_device_record_store_fg23.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\$file") -Destination $overlayFg23
    }
}

if ($EnableHardwareWatchdog) {
    foreach ($file in @("openref_watchdog_driver.h", "openref_watchdog_driver.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\system\common\$file") -Destination $overlayCommon
    }
    foreach ($file in @("openref_reset_cause_fg23.h", "openref_reset_cause_fg23.c")) {
        Copy-Item -Force -Path (Join-Path $repoRootPath "firmware\prototype0\fg23\src\$file") -Destination $overlayFg23
    }
}

$cmake = @"
# OpenRef local overlay. Generated by tools/install_openref_fg23_overlay.ps1.
# This file is included by cmake_gcc/CMakeLists.txt when present.

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_proto0_packet.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_network.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_network_packet.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_security.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_boot_counter.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_secure_network_packet.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_audio_link.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_audio_transport.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_watchdog_gate.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_packet_pair.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_app.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_network_fg23.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_lc3_benchmark.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_security_fg23.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_boot_counter_fg23.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_audio_link_fg23.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_watchdog_fg23.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_watchdog_fg23_sdk.c
)

target_include_directories(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23
)

target_include_directories(slc PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23
)
"@

if ($EnablePersistentBootState) {
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_boot_policy.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_boot_state_store.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_boot_state_store_fg23.c
)
target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_BOOT_STATE_NVM3=1)
"@
}

if ($EnablePersistentDeviceRecord) {
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_device_lifecycle.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_device_record_store.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_device_record_store_fg23.c
)
target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_DEVICE_RECORD_NVM3=1)
"@
}

if ($WatchdogTestHangAfterFeeds -ne 0 -and -not $EnableHardwareWatchdog) {
    throw "-WatchdogTestHangAfterFeeds requires -EnableHardwareWatchdog."
}
if ((-not [string]::IsNullOrWhiteSpace($WatchdogHangMarker) -or
    -not [string]::IsNullOrWhiteSpace($WatchdogBootMarker)) -and
    -not $EnableHardwareWatchdog) {
    throw "Watchdog markers require -EnableHardwareWatchdog."
}
if ($EnableHardwareWatchdog) {
    $watchdogDefinitions = @(
        "OPENREF_APP_WATCHDOG_FG23=1",
        "OPENREF_APP_RESET_CAUSE_FG23=1",
        "OPENREF_APP_WATCHDOG_TEST_HANG_AFTER_FEEDS=$WatchdogTestHangAfterFeeds"
    )
    $watchdogDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $watchdogDefinitions -Label "WATCHDOG_HANG" -Marker $WatchdogHangMarker
    $watchdogDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $watchdogDefinitions -Label "WATCHDOG_BOOT" -Marker $WatchdogBootMarker
    $watchdogDefinitionText = $watchdogDefinitions -join " "
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/common/openref_watchdog_driver.c
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_reset_cause_fg23.c
)
target_compile_definitions(rail_soc_railtest PRIVATE $watchdogDefinitionText)
"@
}

if ($EnableAudioLink -or $EnableAudioProtocolTest -or $EnableAudioProtocolRequestTest) {
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_audio_link_fg23_sdk.c
)
target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_AUDIO_LINK_FG23=1)
"@
}

if ($EnableAudioProtocolTest -or $EnableAudioProtocolRequestTest) {
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_audio_protocol_test_fg23.c
)
target_compile_definitions(rail_soc_railtest PRIVATE
    OPENREF_APP_AUDIO_PROTOCOL_TEST=1
    OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS=$($AudioProtocolTestTransfers)u
    OPENREF_AUDIO_PROTOCOL_REQUEST_TEST=$(if ($EnableAudioProtocolRequestTest) { 1 } else { 0 })
    OPENREF_AUDIO_REQUEST_STALL_TEST=$(if ($EnableAudioRequestStallTest) { 1 } else { 0 })
    OPENREF_AUDIO_DATA_FAULT_TEST=$(if ($EnableAudioDataFaultTest) { 1 } else { 0 })
    OPENREF_AUDIO_DMA_FAILURE_TEST=$(if ($EnableAudioDmaFailureTest) { 1 } else { 0 })
    OPENREF_AUDIO_EXPECT_DMA_FAILURE_RECOVERY=$(if ($EnableAudioDmaFailureTest) { 1 } else { 0 })
    OPENREF_AUDIO_EXPECT_QUEUE_PRESSURE=$(if ($EnableAudioQueuePressureTest) { 1 } else { 0 })
)
"@
}

if ($EnableSpiWireTest) {
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/openref_spi_wire_test_fg23.c
)
target_compile_definitions(rail_soc_railtest PRIVATE
    OPENREF_APP_SPI_WIRE_TEST=1
    OPENREF_SPI_WIRE_TEST_BITRATE=$($SpiWireTestBitRate)u
    OPENREF_SPI_WIRE_TEST_TRANSFERS=$($SpiWireTestTransfers)u
)
"@
}

if ($EnableWatchdog) {
    if ([string]::IsNullOrWhiteSpace($EmlibSourceRoot)) {
        throw "-EnableWatchdog requires -EmlibSourceRoot pointing to the SDK emlib source directory."
    }
    $emlibSourceRootPath = Resolve-Path $EmlibSourceRoot
    $emWdogSource = Join-Path $emlibSourceRootPath "em_wdog.c"
    $emWdogHeader = Join-Path $emlibSourceRootPath "..\inc\em_wdog.h"
    if (-not (Test-Path -LiteralPath $emWdogSource)) {
        throw "Missing SDK watchdog source: $emWdogSource"
    }
    if (-not (Test-Path -LiteralPath $emWdogHeader)) {
        throw "Missing SDK watchdog header: $emWdogHeader"
    }
    Copy-Item -Force -LiteralPath $emWdogSource -Destination $overlayFg23
    Copy-Item -Force -LiteralPath $emWdogHeader -Destination $overlayFg23
    $cmake += @"

target_sources(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/fg23/em_wdog.c
)
target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_WATCHDOG=1)
"@
}

if ($EnableAutoTx) {
    $cmake += @"

target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_AUTOTX=1)
"@
}

if ($EnableAutoRx) {
    $cmake += @"

target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_AUTORX=1)
"@
}

if ($EnableAutoRole) {
    $cmake += @"

target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_AUTOROLE=1)
"@
}

if ($EnableNetwork) {
    $cmake += @"

target_compile_definitions(rail_soc_railtest PRIVATE OPENREF_APP_NETWORK=1 OPENREF_APP_NETWORK_NODE_ID=$NetworkNodeId OPENREF_APP_NETWORK_MEMBER_MASK=$NetworkMemberMask)
"@
}

if ($EnableLc3Benchmark) {
    if ([string]::IsNullOrWhiteSpace($Lc3Root)) {
        throw "-EnableLc3Benchmark requires -Lc3Root pointing to google/liblc3."
    }
    $lc3RootPath = Resolve-Path $Lc3Root
    $lc3Overlay = Join-Path $overlayRoot "lc3"
    New-Item -ItemType Directory -Force -Path (Join-Path $lc3Overlay "include") | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $lc3Overlay "src") | Out-Null
    Copy-Item -Force -Path (Join-Path $lc3RootPath "include\*.h") -Destination (Join-Path $lc3Overlay "include")
    Copy-Item -Force -Path (Join-Path $lc3RootPath "src\*.h") -Destination (Join-Path $lc3Overlay "src")
    Copy-Item -Force -Path (Join-Path $lc3RootPath "src\*.c") -Destination (Join-Path $lc3Overlay "src")
    Copy-Item -Force -Path (Join-Path $lc3RootPath "LICENSE") -Destination $lc3Overlay

    $cmake += @"

file(GLOB OPENREF_LC3_SOURCES CONFIGURE_DEPENDS
    `${CMAKE_CURRENT_LIST_DIR}/../openref/lc3/src/*.c
)
target_sources(rail_soc_railtest PRIVATE `${OPENREF_LC3_SOURCES})
target_include_directories(rail_soc_railtest PRIVATE
    `${CMAKE_CURRENT_LIST_DIR}/../openref/lc3/include
    `${CMAKE_CURRENT_LIST_DIR}/../openref/lc3/src
)
target_compile_definitions(rail_soc_railtest PRIVATE
    OPENREF_APP_LC3_BENCHMARK=1 LC3_PLUS=0 LC3_PLUS_HR=0
)
target_compile_definitions(slc PRIVATE SL_STACK_SIZE=8192)
target_compile_options(rail_soc_railtest PRIVATE -ffast-math)
target_link_libraries(rail_soc_railtest PRIVATE m)
"@
}

$gpioMarkersRequested = $EnableGpioMarkers -or
    -not [string]::IsNullOrWhiteSpace($BuildMarker) -or
    -not [string]::IsNullOrWhiteSpace($QueueMarker) -or
    -not [string]::IsNullOrWhiteSpace($StartMarker) -or
    -not [string]::IsNullOrWhiteSpace($DoneMarker)

if ($gpioMarkersRequested) {
    if (-not $EnableAutoRole) {
        throw "GPIO markers require -EnableAutoRole because marker hooks are compiled only for the AutoRole runtime."
    }
    if ([string]::IsNullOrWhiteSpace($BuildMarker) -and
        [string]::IsNullOrWhiteSpace($QueueMarker) -and
        [string]::IsNullOrWhiteSpace($StartMarker) -and
        [string]::IsNullOrWhiteSpace($DoneMarker)) {
        throw "GPIO markers were requested, but no marker pins were supplied. Add at least one of -BuildMarker, -QueueMarker, -StartMarker, or -DoneMarker."
    }

    $markerDefinitions = @("OPENREF_APP_GPIO_MARKERS=1")
    $markerDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $markerDefinitions -Label "BUILD" -Marker $BuildMarker
    $markerDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $markerDefinitions -Label "QUEUE" -Marker $QueueMarker
    $markerDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $markerDefinitions -Label "START" -Marker $StartMarker
    $markerDefinitions = Add-OpenRefGpioMarkerDefinitions -Definitions $markerDefinitions -Label "DONE" -Marker $DoneMarker
    $markerDefinitionText = $markerDefinitions -join " "

    $cmake += @"

target_compile_definitions(rail_soc_railtest PRIVATE $markerDefinitionText)
"@
}

Set-Content -Path $cmakeOverlay -Value $cmake -Encoding ASCII

if ($InstallAppShim) {
    $appFile = Join-Path $projectRootPath "app.c"
    $backupDir = Join-Path $projectRootPath ".openref-backup"
    $backupFile = Join-Path $backupDir "app.c"
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
    if (-not (Test-Path $backupFile)) {
        Copy-Item -Force -Path $appFile -Destination $backupFile
    }

    $appShim = @"
#include "app.h"
#include "openref_app.h"

void app_init(void)
{
  openref_app_init();
}

void app_process_action(void)
{
  openref_app_process_action();
}
"@

    Set-Content -Path $appFile -Value $appShim -Encoding ASCII
    Write-Host "Installed OpenRef app shim:"
    Write-Host "  $appFile"
    Write-Host "  Backup: $backupFile"
}

Write-Host "Installed OpenRef overlay:"
Write-Host "  $overlayRoot"
Write-Host "  $cmakeOverlay"
