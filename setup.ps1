# Run once from the project folder: .\setup.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
if (-not (Test-Path "$root\.env")) {
    $password = Read-Host "Choose an admin password (8+ characters)"
    if ($password.Length -lt 8 -or $password -match '["#$ ]') { throw 'Use 8+ characters without spaces, quotes, # or $' }
    $secret = -join ((1..64) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) })
    $text = Get-Content "$root\.env.example" -Raw
    $settings = @{
        DATABASE_URL = "sqlite:///./krikbuzz_local.db"; REDIS_ALLOW_FALLBACK = "true"
        SIMULATOR_AUTO_START = "true"; JWT_SECRET_KEY = $secret; SEED_ADMIN_PASSWORD = $password
        GEMINI_API_KEY = ""
    }
    foreach ($key in $settings.Keys) { $text = $text -replace "(?m)^$key=[^\r\n]*", "$key=$($settings[$key])" }
    Set-Content "$root\.env" $text -Encoding ascii
}
Set-Location "$root\backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
Set-Location "$root\frontend"
npm.cmd ci
Set-Location $root
Write-Host "Setup finished. Check the test result above, then run .\start.ps1"
