# Installs the freshly built update ZIP into a copy of every released version,
# using that version's own installer (0.44 beta had none: the new one is used).
param([Parameter(Mandatory)][string]$Package)
$ErrorActionPreference = 'Stop'
$failed = @()
foreach ($tag in 'v0.44-beta','v0.45','v0.45.1','v0.48','v0.49','v0.49.1','v0.49.2','v0.50.0b1','v0.50.0b2','v0.50.0b3','v0.50.0b4','v0.50.0b5','v0.50.0b6','v0.50.0b7','v0.50.0b8','v0.50.0b9','v0.50.0','v0.50.1','v0.51.0','v0.51.1','v0.52.0','v0.60.0','v0.65.0','v0.70.0','v0.71.0','v0.72.0','v0.73.0','v0.74.0','v0.75.0','v0.76.0','v0.77.0','v0.78.0','v0.79.0', 'v0.80.0','v0.81.0','v0.82.0','v0.83.0','v0.83.1','v0.84.0','v0.87.0','v0.87.1','v0.88.0','v0.89.0','v0.90.0','v0.91.0','v0.95.0','v0.95.1','v0.95.2','v0.96.0','v0.96.1','v0.97.0','v0.97.1','v0.98.0','v0.99.0','v0.100.0','v0.100.1','v0.100.2','v0.100.3','v0.100.4','v0.100.5','v0.101.0','v0.101.1','v0.102.0','v0.103.0','v0.104.0','v0.105.0','v0.106.0','v0.107.0','v0.110.0','v0.111.0') {
    $root = Join-Path $env:RUNNER_TEMP "compat-$tag"
    git archive --format=zip --output="$root.zip" $tag
    Expand-Archive -LiteralPath "$root.zip" -DestinationPath $root -Force
    if ($tag -eq 'v0.44-beta') {
        $out = python tools/install_update.py $Package --root $root 2>&1
    } elseif ($tag -like 'v0.45*') {
        $out = python (Join-Path $root 'tools/install_update.py') $Package 2>&1
    } else {
        $out = python (Join-Path $root 'tools/install_update.py') $Package --root $root 2>&1
    }
    $expected = (Select-String -LiteralPath 'FaceForge.pyw' -Pattern "^VERSION = '([^']+)'").Matches[0].Groups[1].Value
    $ok = $LASTEXITCODE -eq 0 -and (Select-String -LiteralPath (Join-Path $root 'FaceForge.pyw') -SimpleMatch "VERSION = '$expected'" -Quiet)
    if ($ok) { Write-Host "OK   $tag" }
    else {
        $failed += $tag
        Write-Host "::error title=Update from $tag failed::$((($out | Select-Object -Last 3) -join ' | '))"
    }
}
if ($failed) { exit 1 }
exit 0
