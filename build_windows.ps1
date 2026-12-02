$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Write-Host '=== WILK v3.0 - budowanie aplikacji Windows ===' -ForegroundColor Cyan
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Nie znaleziono Pythona. Zainstaluj Python 3.11 lub nowszy i zaznacz opcję Add Python to PATH.'
}

py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements.txt
py -3 -m PyInstaller --noconfirm --clean --windowed --name WILK-v3 --collect-all keyring --hidden-import keyring.backends.Windows src\app.py

$exe = Join-Path $PSScriptRoot 'dist\WILK-v3\WILK-v3.exe'
if (-not (Test-Path $exe)) { throw "Nie utworzono pliku: $exe" }

$iscc = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $candidates = @(
        "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    $found = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($found) { $iscc = @{ Source = $found } }
}
if (-not $iscc) {
    Write-Host 'Aplikacja EXE została zbudowana. Aby utworzyć instalator, doinstaluj Inno Setup 6 i uruchom ponownie ten skrypt.' -ForegroundColor Yellow
    exit 0
}

& $iscc.Source (Join-Path $PSScriptRoot 'installer\WILK-v3.iss')
$setup = Join-Path $PSScriptRoot 'installer\Output\WILK-v3-Setup-3.0.0.exe'
if (-not (Test-Path $setup)) { throw 'Nie znaleziono końcowego instalatora.' }
Write-Host "GOTOWE: $setup" -ForegroundColor Green
