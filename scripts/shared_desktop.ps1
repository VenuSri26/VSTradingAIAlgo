[CmdletBinding()]
param([switch]$StartOptionWatch)

# Run from the ordinary Windows desktop profile. This never requests another user's credentials.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$expected = (Resolve-Path -LiteralPath (Join-Path $root '.desktop\venv\Scripts\pythonw.exe')).Path
$profileDir = Join-Path $env:LOCALAPPDATA 'VSTradingAI\Local'
$watchDir = (Get-Content -LiteralPath (Join-Path $profileDir 'option-watch.path') -Raw).Trim()
$watchApp = (Resolve-Path -LiteralPath (Join-Path $watchDir 'Start Option Watch.cmd')).Path
$listener = @(Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 8014 -ErrorAction SilentlyContinue)
if ($listener.Count -ne 1) { throw 'Start VSTradingAI Local from your desktop first.' }
$server = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener[0].OwningProcess)"
$owner = Invoke-CimMethod -InputObject $server -MethodName GetOwnerSid
if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne [Security.Principal.WindowsIdentity]::GetCurrent().User.Value) {
    throw 'VSTradingAI is running under another Windows user. Leave Option Watch stopped.'
}
# The venv redirector may run the underlying Python interpreter as a child.
if (!$server.CommandLine -or $server.CommandLine -notmatch 'local_desktop\.py(?:["\s]|$)') {
    throw 'Port 8014 is not the expected desktop server.'
}
$parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($server.ParentProcessId)"
if ($server.ExecutablePath -ne $expected -and $parent.ExecutablePath -ne $expected) {
    throw 'The active VSTradingAI installation differs from this checkout.'
}
$status = Invoke-RestMethod 'http://127.0.0.1:8014/_desktop/status' -TimeoutSec 8
$health = Invoke-RestMethod 'http://127.0.0.1:8014/healthz' -TimeoutSec 8
if ($status.desktop -ne 'VSTradingAI' -or $status.safe -ne $true -or
    $health.execution_mode -ne 'PAPER_ONLY' -or $health.live_orders_enabled -ne $false) {
    throw 'The desktop safety checks failed.'
}
$busy = [bool](Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
[pscustomobject]@{
    DesktopAccountMatchesVSTradingAI = $true
    OptionWatchPortBusy = $busy
    CurrentCacheOwnerMatches = $status.market.session.same_windows_owner
    AuthenticatedQuotes = $status.market.connected
    QuotesFresh = $status.market.fresh
    LiveOrders = $health.live_orders_enabled
}
if (!$StartOptionWatch) { return }
if ($busy) { throw 'Port 8000 is in use. No second instance was started.' }
# Foreground, same user, no scheduled task, elevation, automatic Telegram messages or saved passwords.
& $watchApp --web-setup --port 8000
