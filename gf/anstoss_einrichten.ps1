$s = "C:\Code\geschaeftsfuehrer\gf\anstoss.ps1"
$plan = @(
  @("07:55","plan","geschichte ai-tricks"), @("09:19","produziere","geschichte"), @("10:49","produziere","ai-tricks"),
  @("12:19","produziere","geschichte"), @("13:49","produziere","ai-tricks"), @("15:19","produziere","geschichte"),
  @("16:49","produziere","ai-tricks"), @("18:19","produziere","geschichte"), @("19:49","produziere","ai-tricks"), @("21:59","bericht+lernen","geschichte ai-tricks"))
foreach ($p in $plan) {
  $name = "GF Anstoss $($p[0].Replace(':',''))"
  $arg = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$s`" -Aufgabe $($p[1]) -Nischen `"$($p[2])`""
  $a = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arg
  $t = New-ScheduledTaskTrigger -Daily -At $p[0]
  $o = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries
  Register-ScheduledTask -TaskName $name -Action $a -Trigger $t -Settings $o -Force | Out-Null
  "$name ok"
}
