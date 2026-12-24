$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Uv {
    if (Get-Command uv -ErrorAction SilentlyContinue) { & uv @args } else { & python -m uv @args }
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}

Invoke-Uv sync
Invoke-Uv run python -m app.init_db
Invoke-Uv run alembic upgrade head
Invoke-Uv run uvicorn app.main:app --reload --port 8000
