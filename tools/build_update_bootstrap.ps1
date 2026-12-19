param([string]$Destination = 'FaceForge-Update-Starter.exe')
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
if (-not (Test-Path -LiteralPath $Compiler)) {
    $Compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework/v4.0.30319/csc.exe'
}
$Files = @(
    'tools/install_update.py',
    'faceforge/__init__.py',
    'faceforge/editor.py',
    'faceforge/update_installer.py',
    'faceforge/updates.py',
    'faceforge/update_messages.json',
    'faceforge/update_ui.py',
    'faceforge/ui_style.py'
)
$Resources = foreach ($File in $Files) {
    '/resource:' + (Join-Path $Root $File) + ',' + $File
}
$BuildArguments = @('/nologo', '/target:winexe', '/platform:anycpu', '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll',
    ('/win32icon:' + (Join-Path $Root 'assets/icon.ico')),
    ('/out:' + [IO.Path]::GetFullPath($Destination)), (Join-Path $Root 'tools/UpdateBootstrap.cs'))
& $Compiler @BuildArguments @Resources
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
