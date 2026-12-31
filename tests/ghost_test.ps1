$wshell = New-Object -ComObject wscript.shell;
$wshell.Run("notepad");
Start-Sleep -Seconds 1;
$wshell.AppActivate("notepad");
Start-Sleep -Milliseconds 100;
$wshell.SendKeys("Hello from Antigravity Ghost{ENTER}");
