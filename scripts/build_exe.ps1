# Build dist\GameTranslator\GameTranslator.exe (self-contained folder, no Python
# needed on the target machine). Run scripts\setup.ps1 and download_models.ps1
# first; needs `pip install pyinstaller` in .venv.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = "$root\.venv\Scripts\python.exe"
$out = "$root\dist\GameTranslator"

# PyInstaller empties the output folder, so keep what the user saved in it
$keep = "game_lines.json", "config.user.json", "glossary.json", "overrides.json", "translation_cache.json"
$saved = "$root\build\userdata"
New-Item -ItemType Directory -Force $saved | Out-Null
foreach ($f in $keep) { if (Test-Path "$out\$f") { Copy-Item "$out\$f" $saved -Force } }

& $py "$root\scripts\run_pyinstaller.py" --noconfirm --windowed --name GameTranslator `
    --icon "$root\src\gametrans\data\icon.ico" `
    --distpath "$root\dist" --workpath "$root\build" --specpath "$root\build" `
    --paths "$root\src" `
    --add-data "$root\src\gametrans\data;gametrans/data" `
    --collect-submodules gametrans `
    --collect-all rapidocr_onnxruntime `
    --collect-all dxcam `
    --exclude-module pytest --exclude-module sacrebleu --exclude-module huggingface_hub `
    --exclude-module sympy --exclude-module tkinter `
    "$root\scripts\exe_launcher.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($LASTEXITCODE)" }

# cuBLAS for the NLLB fallback on GPU (llama-server brings its own CUDA DLLs)
$cublas = "$out\_internal\nvidia\cublas\bin"
New-Item -ItemType Directory -Force $cublas | Out-Null
Copy-Item "$root\.venv\Lib\site-packages\nvidia\cublas\bin\cublas*.dll" $cublas -Force

Copy-Item "$root\config.default.json", "$root\LICENSES.md" $out -Force
foreach ($d in "presets", "profiles", "models", "runtime") {
    Copy-Item "$root\$d" $out -Recurse -Force
}
foreach ($f in $keep) {
    if (Test-Path "$saved\$f") { Copy-Item "$saved\$f" $out -Force }
    elseif (($f -ne "translation_cache.json") -and (Test-Path "$root\$f")) { Copy-Item "$root\$f" $out -Force }
}

Write-Host "Built: $out\GameTranslator.exe"
