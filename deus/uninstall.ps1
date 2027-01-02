# Removes the brain and gives the DEUS window its automatic AI choice back. Files in the Deus work folder stay.
$ErrorActionPreference = 'Stop'
$core = Join-Path $env:LOCALAPPDATA 'DeusCore'
if (Get-Process DEUS -ErrorAction SilentlyContinue) { Write-Host 'Close DEUS first, also from the icon near the clock.'; return }
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
  Where-Object { $_.ExecutablePath -eq (Join-Path $core 'python\pythonw.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
$config = Join-Path $env:LOCALAPPDATA 'DEUS\config.json'
if (Test-Path $config) {
  $c = [IO.File]::ReadAllText($config) | ConvertFrom-Json
  $c.provider = 'auto'; $c.api_keys.openai = ''; $c.base_urls.openai = ''; $c.models.openai = ''
  [IO.File]::WriteAllText($config, ($c | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding $false))
}
foreach ($place in 'Desktop', 'Startup') {
  foreach ($name in 'דאוס.lnk', 'חיבור דאוס.lnk', 'בדיקת דאוס.lnk', 'השיחה עם דאוס.lnk') {
    $link = Join-Path ([Environment]::GetFolderPath($place)) $name
    if (Test-Path $link) { Remove-Item $link }
  }
}
Start-Sleep 1
Remove-Item $core -Recurse -Force
Write-Host 'The brain was removed. To remove the window too: Settings, Apps, DEUS.' -ForegroundColor Green
