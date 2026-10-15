# Start Wayfarer (backend + frontend) with one command:  .\run.ps1
# Ctrl+C stops both servers.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'

# First-run setup
if (-not (Test-Path $python)) {
    Write-Host 'Creating backend virtual environment...'
    py -3.11 -m venv (Join-Path $root 'backend\.venv')
    & $python -m pip install -r (Join-Path $root 'backend\requirements.txt')
}
if (-not (Test-Path (Join-Path $root 'frontend\node_modules'))) {
    Write-Host 'Installing frontend packages...'
    Push-Location (Join-Path $root 'frontend'); npm install; Pop-Location
}

# Stop any earlier Wayfarer servers still holding the ports
foreach ($port in 8000, 5173) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object {
        $proc = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        if ($proc -and $proc.ProcessName -in 'python', 'node') {
            Write-Host "Stopping old $($proc.ProcessName) on port $port"
            Stop-Process -Id $proc.Id -Force
        } elseif ($proc) {
            throw "Port $port is used by '$($proc.ProcessName)'. Close it and run again."
        }
    }
}

$backend = Start-Process -FilePath $python -ArgumentList '-m', 'uvicorn', 'app.main:app', '--port', '8000' `
    -WorkingDirectory (Join-Path $root 'backend') -NoNewWindow -PassThru

Write-Host ''
Write-Host 'Wayfarer:  http://localhost:5173   (API http://localhost:8000/docs)' -ForegroundColor Green
Write-Host 'Press Ctrl+C to stop.' -ForegroundColor Green
Write-Host ''

try {
    Push-Location (Join-Path $root 'frontend')
    npm run dev
} finally {
    Pop-Location
    Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
}
