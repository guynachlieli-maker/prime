# Removes Deus. If the older DEUS window is installed, it gets its automatic AI choice back. Files in the Deus work folder stay.
$ErrorActionPreference = 'Stop'
$core = Join-Path $env:LOCALAPPDATA 'DeusCore'
if (Get-Process DEUS -ErrorAction SilentlyContinue) { Write-Host 'Close DEUS first, also from the icon near the clock.'; return }
foreach ($part in 'watch.py', '') {
  Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
    Where-Object { $_.ExecutablePath -like "$core\python\*" -and "$($_.CommandLine)" -like "*$part*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' 'Deus' -ErrorAction SilentlyContinue
$config = Join-Path $env:LOCALAPPDATA 'DEUS\config.json'
if (Test-Path $config) {
  $c = [IO.File]::ReadAllText($config) | ConvertFrom-Json
  $c.provider = 'auto'; $c.api_keys.openai = ''; $c.base_urls.openai = ''; $c.models.openai = ''
  [IO.File]::WriteAllText($config, ($c | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding $false))
}
foreach ($place in 'Desktop', 'Startup') {
  foreach ($name in 'דאוס.lnk', 'דאוס הישן.lnk', 'חיבור דאוס.lnk', 'בדיקת דאוס.lnk', 'השיחה עם דאוס.lnk') {
    $link = Join-Path ([Environment]::GetFolderPath($place)) $name
    if (Test-Path $link) { Remove-Item $link }
  }
}
Start-Sleep 1
Remove-Item $core -Recurse -Force
Write-Host 'Deus was removed. To remove the older window too: Settings, Apps, DEUS.' -ForegroundColor Green
