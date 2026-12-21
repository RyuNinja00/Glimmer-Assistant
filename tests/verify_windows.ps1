# Verify the signed Windows payload without installing a certificate or running the launcher.
param(
    [Parameter(Mandatory=$true)][string]$Executable,
    [Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Destination,
    [Parameter(Mandatory=$true)][string]$Thumbprint
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Security.Cryptography.Pkcs
Add-Type -AssemblyName System.IO.Compression
$exe = (Resolve-Path -LiteralPath $Executable).Path
$root = (Resolve-Path -LiteralPath $Source).Path
if (Test-Path -LiteralPath $Destination) { throw 'Use an empty new destination.' }
$sig = Get-AuthenticodeSignature -LiteralPath $exe
if ($sig.SignerCertificate.Thumbprint -ne $Thumbprint) { throw 'Unexpected signer' }
if ($sig.Status -notin @('Valid','UnknownError','NotTrusted')) { throw $sig.Status }
$raw = [IO.File]::ReadAllBytes($exe)
$optional = [BitConverter]::ToInt32($raw,60)+24
if ([BitConverter]::ToUInt16($raw,$optional) -ne 0x20b) { throw 'Expected PE32+' }
$check = $optional + 64
$directory = $optional + 112 + 32
$start = [BitConverter]::ToInt32($raw,$directory)
$size = [BitConverter]::ToInt32($raw,$directory+4)
if ($start+$size -ne $raw.Length -or $size -lt 16) { throw 'Unexpected certificate table' }
$cms = [Security.Cryptography.Pkcs.SignedCms]::new()
$cms.Decode([byte[]]$raw[($start+8)..($raw.Length-1)])
$cms.CheckSignature($true)
if ($cms.SignerInfos.Count -ne 1 -or $cms.SignerInfos[0].Certificate.Thumbprint -ne $Thumbprint) {
    throw 'Unexpected signing identity'
}
foreach ($counter in $cms.SignerInfos[0].CounterSignerInfos) { $counter.CheckSignature($true) }
function Test-GlimmerImageDigest([byte[]]$Bytes) {
    # Contiguous sections produced by this launcher's x64 C# compiler.
    $hash = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.MemoryStream]::new()
    try {
        $stream.Write($Bytes,0,$check)
        $stream.Write($Bytes,$check+4,$directory-$check-4)
        $stream.Write($Bytes,$directory+8,$start-$directory-8)
        $digest = [BitConverter]::ToString($hash.ComputeHash($stream.ToArray()))
        return [BitConverter]::ToString($cms.ContentInfo.Content).EndsWith("04-20-"+$digest)
    } finally { $stream.Dispose(); $hash.Dispose() }
}
if (-not (Test-GlimmerImageDigest $raw)) { throw 'PE image digest mismatch' }
$copy = $raw.Clone()
$copy[1024] = $copy[1024] -bxor 1
if (Test-GlimmerImageDigest $copy) { throw 'Negative control failed' }
$assembly = [Reflection.Assembly]::Load($raw)
$stream = $assembly.GetManifestResourceStream('Workshop.zip')
$zip = [IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read)
try {
    $dest = (New-Item -ItemType Directory -Path $Destination).FullName
    $names = @{'SHA256SUMS' = (Get-FileHash -LiteralPath (Join-Path $root 'SHA256SUMS')).Hash}
    foreach ($line in Get-Content -LiteralPath (Join-Path $root 'SHA256SUMS')) {
        $pair = $line -split '  ',2
        $names.Add($pair[1],$pair[0])
    }
    $count = $names.Count
    foreach ($entry in $zip.Entries) {
        $name = $entry.FullName
        $file = [IO.Path]::GetFullPath((Join-Path $dest $name))
        if (-not $names.ContainsKey($name) -or -not $file.StartsWith($dest+'\')) { throw 'Unexpected entry' }
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file))
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$file)
        if ((Get-FileHash -LiteralPath $file).Hash -ne $names[$name] -or
            (Get-FileHash -LiteralPath (Join-Path $root $name)).Hash -ne $names[$name]) { throw "Mismatch $name" }
        $names.Remove($name)
    }
    if ($names.Count) { throw 'Incomplete payload' }
    Copy-Item -LiteralPath $exe -Destination (Join-Path $dest 'Glimmer.exe')
    [PSCustomObject]@{
        Version=(Get-Item -LiteralPath $exe).VersionInfo.FileVersion
        SHA256=(Get-FileHash -LiteralPath $exe).Hash
        Signer=$sig.SignerCertificate.Subject
        WindowsStatus=$sig.Status
        StatusMessage=$sig.StatusMessage
        Timestamp=$sig.TimeStamperCertificate.Subject
        Countersignatures=$cms.SignerInfos[0].CounterSignerInfos.Count
        VerifiedFiles=$count
    }
} finally { $zip.Dispose(); $stream.Dispose() }
