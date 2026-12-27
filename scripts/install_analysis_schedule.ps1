$ErrorActionPreference = "Stop"
if ((Get-TimeZone).Id -ne 'India Standard Time') { throw 'Requires Windows India Standard Time' }
$root = Split-Path -Parent $PSScriptRoot
$python = (Resolve-Path -LiteralPath (Join-Path $root '.desktop\venv\Scripts\pythonw.exe')).Path
$launcher = (Resolve-Path -LiteralPath (Join-Path $root 'scripts\local_desktop.py')).Path
$name = 'VSTradingAI Local - Read-only analysis'
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$old = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($old -and $old.Actions.Execute -ne $python) { throw 'Unrelated task with same name' }
$action = New-ScheduledTaskAction -Execute $python -Argument ('-I -B "' + $launcher + '" --no-browser --scheduled') -WorkingDirectory $root
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$trigger = New-ScheduledTaskTrigger -Daily -At '08:30'
$extra = @()
$config = Join-Path $env:LOCALAPPDATA 'VSTradingAI/Local/paper.json'
if (Test-Path -LiteralPath $config) {
    $calendar = (Get-Content -LiteralPath $config -Raw | ConvertFrom-Json).sessions
    foreach ($day in $calendar.PSObject.Properties) {
        if ($day.Value) {
            $start = [datetime]::ParseExact(($day.Name + ' ' + $day.Value[0]),'yyyy-MM-dd HH:mm',$null).AddMinutes(-45)
            if ($start -gt (Get-Date)) { $extra += New-ScheduledTaskTrigger -Once -At $start }
        }
    }
}
$login = New-ScheduledTaskTrigger -AtLogOn -User $user
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Trigger (@($trigger,$login) + $extra) -Principal $principal -Settings $settings -Force | Select-Object TaskName,State
Get-ScheduledTaskInfo -TaskName $name | Select-Object NextRunTime
