<#
.SYNOPSIS
  Pack the QUINTET code and frozen inputs into one file for a Linux cloud box.
.EXAMPLE
  .\Make-CloudBundle.ps1     # writes LOBE-Arena\lobe20-cloud-bundle.tar.gz and its .sha256
.NOTES
  Contents: lobe/code (this experiment folder), lobe/inputs (frozen openings, prior-cohort exclusions,
  audit positions, the locally verified bench of all 16 builds, SHA256SUMS). No binaries, networks,
  secrets or results. Every text file must have LF line endings, or bash and patching fail on Linux.
#>
param(
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [string]$OutFile = ""
)
$ErrorActionPreference = "Stop"
$Exp = Split-Path $PSScriptRoot
if (-not $OutFile) { $OutFile = "$Arena\lobe20-cloud-bundle.tar.gz" }
$Lf = New-Object System.Text.UTF8Encoding($false)

$bad = Get-ChildItem $Exp -Recurse -File -Include *.sh, *.py, *.patch, *.h, *.cpp, *.json |
       Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and [IO.File]::ReadAllText($_.FullName).Contains("`r") }
if ($bad) { throw "CRLF line endings (restore LF first, e.g. git show HEAD:<file> > <file>): $($bad.FullName -join ', ')" }

$stage = Join-Path $env:TEMP ("lobe20-bundle-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory "$stage\lobe\inputs" | Out-Null
Copy-Item $Exp "$stage\lobe\code" -Recurse
Get-ChildItem "$stage\lobe\code" -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Copy-Item "$Arena\arena-openings-v1.epd", "$Arena\rd001-offline\exclusions-fen4.txt", "$Arena\lobe20-audit\diagnostic-376.epd" "$stage\lobe\inputs\"

$m = Get-Content -Raw "$Arena\lobe20-quintet-build-v3\build-manifest.json" | ConvertFrom-Json
if ($m.status -ne "verified_builds") { throw "Local build v3 is not verified" }
$rows = foreach ($p in $m.builds.PSObject.Properties) { '  "{0}": {1}' -f $p.Name, $p.Value.bench }
[IO.File]::WriteAllText("$stage\lobe\inputs\expected-bench.json", "{`n" + ($rows -join ",`n") + "`n}`n", $Lf)
$sums = Get-ChildItem "$stage\lobe\inputs" -File | ForEach-Object {
    "{0}  {1}" -f (Get-FileHash -Algorithm SHA256 $_.FullName).Hash.ToLower(), $_.Name }
[IO.File]::WriteAllText("$stage\lobe\inputs\SHA256SUMS", ($sums -join "`n") + "`n", $Lf)

& tar.exe -czf $OutFile -C $stage lobe
if ($LASTEXITCODE) { throw "tar failed" }
Remove-Item $stage -Recurse -Force
$h = (Get-FileHash -Algorithm SHA256 $OutFile).Hash.ToLower()
[IO.File]::WriteAllText("$OutFile.sha256", "$h  $(Split-Path $OutFile -Leaf)`n", $Lf)
Write-Host "Bundle: $OutFile ($([math]::Round((Get-Item $OutFile).Length / 1MB, 1)) MB)  sha256 $h"
