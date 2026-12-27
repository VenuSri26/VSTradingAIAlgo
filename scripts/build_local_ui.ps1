$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..\frontend')
$previous = $env:VITE_API_BASE_URL
try {
    $env:VITE_API_BASE_URL = 'http://127.0.0.1:8014'
    node node_modules/typescript/bin/tsc -p tsconfig.app.json --noEmit
    if ($LASTEXITCODE) { throw 'Dashboard type check failed' }
    node node_modules/vite/bin/vite.js build --mode desktop --outDir ../.desktop/ui
    if ($LASTEXITCODE) { throw 'Dashboard build failed' }
} finally {
    $env:VITE_API_BASE_URL = $previous
    Pop-Location
}
