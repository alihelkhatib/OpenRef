[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ZephyrBase,
    [Parameter(Mandatory = $true)]
    [string]$Liblc3Root,
    [string]$ZephyrSdkInstall,
    [string]$SeggerRoot,
    [string]$BuildDirectory = "artifacts/local/alif-e3-openref-benchmark",
    [ValidateSet("alif_e7_dk/ae302f80f55d5xx/rtss_hp", "alif_e7_ak/ae722f80f55d5xx/rtss_hp")]
    [string]$Board = "alif_e7_dk/ae302f80f55d5xx/rtss_hp",
    [switch]$Pristine
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$ZephyrBase = [IO.Path]::GetFullPath($ZephyrBase)
$Liblc3Root = [IO.Path]::GetFullPath($Liblc3Root)
$ZephyrSdkInstall = if ([string]::IsNullOrWhiteSpace($ZephyrSdkInstall)) {
    $null
} else {
    [IO.Path]::GetFullPath($ZephyrSdkInstall)
}
$BuildDirectory = [IO.Path]::GetFullPath((Join-Path $repoRoot $BuildDirectory))
$source = Join-Path $repoRoot "firmware\audio_processor\targets\alif_ensemble_e3\benchmark_target"
$board = $Board
$workspace = Split-Path -Parent $ZephyrBase
$SeggerRoot = if ([string]::IsNullOrWhiteSpace($SeggerRoot)) {
    Join-Path $workspace "modules\debug\segger"
} else {
    [IO.Path]::GetFullPath($SeggerRoot)
}

foreach ($required in @(
    (Join-Path $ZephyrBase "share\zephyr-package\cmake\ZephyrConfig.cmake"),
    (Join-Path $Liblc3Root "zephyr\module.yml"),
    (Join-Path $source "CMakeLists.txt")
)) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "Missing Alif benchmark build prerequisite: $required"
    }
}
if ($null -ne $ZephyrSdkInstall) {
    $compiler = Join-Path $ZephyrSdkInstall "arm-zephyr-eabi\bin\arm-zephyr-eabi-gcc.exe"
    if (-not (Test-Path -LiteralPath $compiler)) {
        throw "Missing Zephyr SDK ARM compiler: $compiler"
    }
    $env:ZEPHYR_TOOLCHAIN_VARIANT = "zephyr"
    $env:ZEPHYR_SDK_INSTALL_DIR = $ZephyrSdkInstall
}
if (-not (Get-Command west -ErrorAction SilentlyContinue)) {
    throw "west is not on PATH. Install it in an isolated Zephyr Python environment before building."
}

$zephyrModules = @($Liblc3Root)
if ($board -eq "alif_e7_ak/ae722f80f55d5xx/rtss_hp") {
    $seggerModule = Join-Path $SeggerRoot "zephyr\module.yml"
    if (-not (Test-Path -LiteralPath $seggerModule)) {
        throw "E7 AppKit RTT capture requires the manifest-pinned SEGGER module: $seggerModule"
    }
    $zephyrModules += $SeggerRoot
}

$env:ZEPHYR_BASE = $ZephyrBase
$westArgs = @("build")
if ($Pristine) {
    $westArgs += "-p", "always"
}
$westArgs += "-b", $board, "-d", $BuildDirectory, $source,
    "--", "-DZEPHYR_EXTRA_MODULES=$($zephyrModules -join ';')"
Push-Location $workspace
try {
    & west @westArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Alif OpenRef benchmark build failed: $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}

$elf = Join-Path $BuildDirectory "zephyr\zephyr.elf"
if (-not (Test-Path -LiteralPath $elf)) {
    throw "Alif benchmark build produced no ELF: $elf"
}
Write-Host "OpenRef Alif benchmark ELF ($board): $elf"
