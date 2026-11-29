$ErrorActionPreference = 'Stop'

$RootDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$RunnerReleaseDir = Join-Path $RootDir 'apps/leo_app/build/windows/x64/runner/Release'
$NativeDll = Join-Path $RootDir 'build/windows-native/x64/leo_llama_backend.dll'
$NativeChecksums = Join-Path $RootDir 'build/windows-native/x64/SHA256SUMS.txt'
$OutputDir = Join-Path $RootDir 'build/release/windows-x64'
$StageDir = Join-Path $OutputDir 'Leo-Windows-x64'
$ZipPath = Join-Path $OutputDir 'Leo-Windows-x64.zip'

if (-not (Test-Path -LiteralPath $RunnerReleaseDir -PathType Container)) {
    throw "Flutter Windows Release output is missing: $RunnerReleaseDir"
}
if (-not (Test-Path -LiteralPath $NativeDll -PathType Leaf)) {
    throw "Leo native runtime DLL is missing: $NativeDll"
}
if (-not (Test-Path -LiteralPath $NativeChecksums -PathType Leaf)) {
    throw "Native runtime checksum manifest is missing: $NativeChecksums"
}

$Executable = Join-Path $RunnerReleaseDir 'leo_app.exe'
if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
    throw "Expected Flutter Release executable is missing: $Executable"
}

if (Test-Path -LiteralPath $OutputDir) {
    Remove-Item -LiteralPath $OutputDir -Recurse -Force
}
New-Item -ItemType Directory -Path $StageDir -Force | Out-Null
Get-ChildItem -LiteralPath $RunnerReleaseDir -Force | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $StageDir -Recurse -Force
}
Copy-Item -LiteralPath $NativeDll -Destination $StageDir -Force
Copy-Item -LiteralPath $NativeChecksums -Destination (Join-Path $StageDir 'NATIVE_SHA256SUMS.txt') -Force

$LicensesDir = Join-Path $StageDir 'licenses'
New-Item -ItemType Directory -Path $LicensesDir -Force | Out-Null
Copy-Item -Path (Join-Path $RootDir 'licenses/*') -Destination $LicensesDir -Recurse -Force
Copy-Item -LiteralPath (Join-Path $RootDir 'docs/audit/LICENSING_REGISTER.md') -Destination (Join-Path $LicensesDir 'LICENSING_REGISTER.md') -Force

@'
Leo for Windows — x64 Release

1. Extract the complete Leo-Windows-x64 folder to a location you control.
2. Keep the contents of the folder together; do not move the executable away from its data and DLL files.
3. Run leo_app.exe.
4. Import a compatible GGUF model from the in-app Model Library before starting local inference.

The application package does not contain model weights or optional voice packs.
'@ | Set-Content -LiteralPath (Join-Path $StageDir 'README.txt') -Encoding utf8

Compress-Archive -Path (Join-Path $StageDir '*') -DestinationPath $ZipPath -CompressionLevel Optimal -Force

# Re-open the exact archive that will be distributed. This catches missing
# runtime/license files, unsafe paths, duplicate entries and unreadable data
# before the package is marked as a successful Release artifact.
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Archive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
try {
    $Entries = @($Archive.Entries)
    $EntryNames = @($Entries | ForEach-Object { $_.FullName.Replace('\', '/') })
    if ($EntryNames.Count -eq 0) { throw 'Windows Release archive is empty.' }
    if (($EntryNames | Select-Object -Unique).Count -ne $EntryNames.Count) {
        throw 'Windows Release archive contains duplicate entry names.'
    }
    foreach ($Name in $EntryNames) {
        if ($Name.StartsWith('/') -or $Name -match '(^|/)\.\.(/|$)' -or $Name -match '^[A-Za-z]:') {
            throw "Unsafe path in Windows Release archive: $Name"
        }
    }
    foreach ($Required in @('leo_app.exe', 'leo_llama_backend.dll', 'README.txt', 'licenses/LICENSING_REGISTER.md')) {
        if ($EntryNames -notcontains $Required) {
            throw "Windows Release archive is missing required entry: $Required"
        }
    }
    foreach ($Entry in $Entries) {
        if ($Entry.FullName.EndsWith('/')) { continue }
        $Stream = $Entry.Open()
        try {
            $Buffer = New-Object byte[] 65536
            while ($Stream.Read($Buffer, 0, $Buffer.Length) -gt 0) { }
        } finally {
            $Stream.Dispose()
        }
    }
} finally {
    $Archive.Dispose()
}

$ZipHash = (Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256).Hash.ToLowerInvariant()
"$ZipHash  Leo-Windows-x64.zip" | Set-Content -LiteralPath (Join-Path $OutputDir 'SHA256SUMS.txt') -Encoding ascii

if ((Get-Item -LiteralPath $ZipPath).Length -le 0) {
    throw 'Windows Release archive is empty.'
}
Write-Host "Windows x64 portable Release package created: $ZipPath"
Write-Host "SHA-256: $ZipHash"
