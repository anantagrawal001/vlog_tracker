$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
}
& $python -m pip install flask waitress pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Could not install build dependencies.' }
& $python -m PyInstaller --noconfirm --onefile --name IndiaVlogTracker --add-data 'templates;templates' --add-data 'static;static' server.py
if ($LASTEXITCODE -ne 0) { throw 'Windows executable build failed.' }
Write-Output (Join-Path $PSScriptRoot 'dist\IndiaVlogTracker.exe')
