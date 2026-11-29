$ErrorActionPreference = 'Stop'
# CMake 3.15+ enables CMP0091 behavior expected by audioplayers_windows.
$RootDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$AppDir = Join-Path $RootDir 'apps/leo_app'
$RunnerCMake = Join-Path $AppDir 'windows/CMakeLists.txt'

if (-not (Get-Command flutter -ErrorAction SilentlyContinue)) {
    throw 'Flutter SDK is required to prepare the Windows runner.'
}

if (-not (Test-Path $RunnerCMake)) {
    # `flutter create` can rewrite pubspec.lock while adding the Windows runner.
    # Keep the checked-in dependency graph byte-for-byte reproducible.
    $LockFile = Join-Path $AppDir 'pubspec.lock'
    $LockFileExisted = Test-Path -LiteralPath $LockFile -PathType Leaf
    $LockBackup = $null
    if ($LockFileExisted) {
        $LockBackup = [System.IO.Path]::GetTempFileName()
        Copy-Item -LiteralPath $LockFile -Destination $LockBackup -Force
    }

    Push-Location $AppDir
    try {
        flutter create --platforms=windows --org ai.leo --project-name leo_app --no-pub .
        if ($LASTEXITCODE -ne 0) { throw 'Flutter failed to generate the Windows runner.' }
    } finally {
        Pop-Location
        try {
            if ($LockFileExisted) {
                Copy-Item -LiteralPath $LockBackup -Destination $LockFile -Force
                $BackupHash = (Get-FileHash -LiteralPath $LockBackup -Algorithm SHA256).Hash
                $RestoredHash = (Get-FileHash -LiteralPath $LockFile -Algorithm SHA256).Hash
                if ($BackupHash -ne $RestoredHash) {
                    throw 'The committed pubspec.lock could not be restored after Windows scaffold generation.'
                }
            } else {
                # A scaffold-generated placeholder must not be treated as a resolved lockfile.
                Remove-Item -LiteralPath $LockFile -Force -ErrorAction SilentlyContinue
            }
        } finally {
            if ($null -ne $LockBackup -and (Test-Path -LiteralPath $LockBackup)) {
                Remove-Item -LiteralPath $LockBackup -Force
            }
        }
    }
}

$Configurator = Join-Path $RootDir 'scripts/configure_windows_release_cmake.py'
$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCommand) {
    throw 'Python 3 is required to configure the generated Windows CMake runner.'
}
& $PythonCommand.Source $Configurator $RunnerCMake
if ($LASTEXITCODE -ne 0) {
    throw 'Windows Release-only CMake configuration failed.'
}
