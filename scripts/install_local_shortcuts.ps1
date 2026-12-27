$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = (Resolve-Path -LiteralPath (Join-Path $root '.desktop\venv\Scripts\pythonw.exe')).Path
$scriptPath = (Resolve-Path -LiteralPath (Join-Path $root 'scripts\local_desktop.py')).Path
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$shell = New-Object -ComObject WScript.Shell
foreach ($action in 'Start','Stop') {
    $name = if ($action -eq 'Start') { 'VSTradingAI Local' } else { 'Stop VSTradingAI Local' }
    $path = Join-Path $desktop "$name.lnk"
    $link = $shell.CreateShortcut($path)
    if ((Test-Path -LiteralPath $path) -and $link.TargetPath -ne $python) {
        throw "A different shortcut already exists at $path"
    }
    $link.TargetPath = $python
    $link.WorkingDirectory = $root
    $link.Arguments = '-I -B "' + $scriptPath + '"'
    $link.Description = 'Start local VSTradingAI dashboard with read-only Zerodha data'
    $link.IconLocation = "$env:SystemRoot\System32\shell32.dll,13"
    if ($action -eq 'Stop') {
        $link.Arguments += ' --stop'
        $link.Description = 'Stop only the local VSTradingAI dashboard and back up the journal'
        $link.IconLocation = "$env:SystemRoot\System32\shell32.dll,131"
    }
    $link.Save()
    $saved = $shell.CreateShortcut($path)
    if ($saved.TargetPath -ne $python -or $saved.Arguments -ne $link.Arguments) { throw "Shortcut verification failed" }
    Write-Output $path
}
