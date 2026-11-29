param(
    [Parameter(Mandatory = $true)]
    [string]$PackageZip,
    [int]$StartupWaitSeconds = 12
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $PackageZip -PathType Leaf)) {
    throw "Windows qualification package is missing: $PackageZip"
}
$PackageZip = (Resolve-Path -LiteralPath $PackageZip).Path
$TempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("leo-windows-smoke-" + [guid]::NewGuid().ToString('N'))
$Process = $null
try {
    New-Item -ItemType Directory -Path $TempRoot -Force | Out-Null
    Expand-Archive -LiteralPath $PackageZip -DestinationPath $TempRoot -Force

    $Executable = Join-Path $TempRoot 'leo_app.exe'
    $NativeDll = Join-Path $TempRoot 'leo_llama_backend.dll'
    $Readme = Join-Path $TempRoot 'README.txt'
    $LicenseRegister = Join-Path $TempRoot 'licenses/LICENSING_REGISTER.md'
    foreach ($Required in @($Executable, $NativeDll, $Readme, $LicenseRegister)) {
        if (-not (Test-Path -LiteralPath $Required -PathType Leaf)) {
            throw "Windows portable package is missing a required file: $Required"
        }
    }

    $Process = Start-Process -FilePath $Executable -WorkingDirectory $TempRoot -PassThru
    Start-Sleep -Seconds $StartupWaitSeconds
    $Process.Refresh()
    if ($Process.HasExited) {
        throw "Leo Windows application exited during startup (exit code: $($Process.ExitCode))."
    }

    Write-Host "WINDOWS RUNTIME SMOKE PASSED: packaged Leo process remained alive for $StartupWaitSeconds seconds."
}
finally {
    if ($Process) {
        $Running = Get-Process -Id $Process.Id -ErrorAction SilentlyContinue
        if ($Running) {
            Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue
        }
    }
    if (Test-Path -LiteralPath $TempRoot) {
        Remove-Item -LiteralPath $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
