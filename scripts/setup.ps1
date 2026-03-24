param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$python = Join-Path (Resolve-Path ".venv").Path "Scripts\python.exe"

& $python -m pip install --upgrade pip

if (-not $SkipInstall) {
    & $python -m pip install -r requirements.txt
    & $python -m pip install -e .
}
