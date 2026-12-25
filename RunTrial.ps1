$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path $python)) {throw "Complete README environment setup first."}
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) {throw "Test failed. See output."}
$folder="outputs\Trial_$(Get-Date -Format yyyyMMdd_HHmmss)"
& $python main.py --input examples\Foundation_Input_Beta02_D_Hidaka.xlsx --output $folder --sheets both --details
if ($LASTEXITCODE -ne 0) {throw "Generation failed."}
Write-Host "Review files in $folder"
