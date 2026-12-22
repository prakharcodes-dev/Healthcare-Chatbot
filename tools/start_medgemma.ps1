param([int]$Port = 8000)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Project Python environment was not found.' }

# Collect the existing key privately before stopping any running service.
$secureKey = Read-Host 'Paste the existing Render MEDGEMMA_API_KEY' -AsSecureString
$key = [System.Net.NetworkCredential]::new('', $secureKey).Password
if ([string]::IsNullOrWhiteSpace($key)) { throw 'No key entered. The running service was left unchanged.' }

$listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
$owners = @($listeners | Select-Object -ExpandProperty OwningProcess -Unique)
foreach ($owner in $owners) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$owner"
    if (-not $process -or $process.Name -notmatch '^python(w)?\.exe$' -or
        $process.CommandLine -notmatch 'uvicorn\s+ai_service\.main:app' -or
        $process.CommandLine -notmatch "--port\s+$Port(\s|$)") {
        throw "Port $Port belongs to another process. Nothing was stopped."
    }
}
foreach ($owner in $owners) { Stop-Process -Id $owner -Force }

$previousKey = $env:MEDGEMMA_API_KEY
try {
    $env:MEDGEMMA_API_KEY = $key
    $env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
    $env:OLLAMA_MODEL = 'medgemma:4b'
    Push-Location $root
    try {
        & $python -m uvicorn ai_service.main:app --host 127.0.0.1 --port $Port --no-access-log
    } finally { Pop-Location }
} finally {
    $env:MEDGEMMA_API_KEY = $previousKey
    $key = $null
    $secureKey.Dispose()
}
