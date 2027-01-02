# Installs Deus for the current Windows user: his body (eye, ears, voice, hands), his brain, and Claude Code behind it.
# No administrator rights. Every download is pinned or official.
#   irm https://raw.githubusercontent.com/guynachlieli-maker/prime/claude/magical-ptolemy-af918t/deus/install.ps1 | iex
& {
param([string]$Source = $env:DEUS_SOURCE, [bool]$Quiet = [bool]$env:DEUS_QUIET)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Windows.Forms

$Raw = 'https://raw.githubusercontent.com/guynachlieli-maker/prime/claude/magical-ptolemy-af918t/deus'
$PythonUrl = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
$PythonHash = '4ACBED6DD1C744B0376E3B1CF57CE906F9DC9E95E68824584C8099A63025A3C3'
$Files = 'core/core.py','core/policy.py','core/hands.py','core/setup_me.py','core/persona.md','core/references.md','core/open_talk.py','body/body.py','body/call.npz','body/ears.py','body/eye.py','body/iris.glsl','body/iris.py','body/lines.py','body/mouth.py','body/packages.json','body/sense.py','body/tools.py','body/watch.py','body/who.py','body/windows.py','body/deus.ico','skills/computer/SKILL.md','skills/diary/SKILL.md','skills/games/SKILL.md','skills/learn/SKILL.md','skills/match/SKILL.md','skills/message/SKILL.md','skills/morning/SKILL.md','skills/research/SKILL.md','skills/sponsors/SKILL.md','skills/tidy/SKILL.md','skills/video/SKILL.md','skills/where/SKILL.md','uninstall.ps1'

$Home_ = Join-Path $env:LOCALAPPDATA 'DeusCore'
$Work = Join-Path $env:USERPROFILE 'Deus'
$Deus = Join-Path $env:LOCALAPPDATA 'Programs\DEUS\DEUS.exe'
$Temp = Join-Path $env:TEMP ('deus-' + [guid]::NewGuid().ToString('N'))
$Utf8 = New-Object Text.UTF8Encoding $false

function Say($n, $text) { Write-Host "[$n/5] $text" -ForegroundColor Cyan }
function Tell($text) {
  if ($Quiet) { return }
  $rtl = [Windows.Forms.MessageBoxOptions]::RtlReading -bor [Windows.Forms.MessageBoxOptions]::RightAlign
  [void][Windows.Forms.MessageBox]::Show($text, 'DEUS', 'OK', 'Information', 'Button1', $rtl)
}
function Fetch($url, $target, $hash) {
  for ($try = 1; ; $try++) {
    try { (New-Object Net.WebClient).DownloadFile($url, $target); break } catch { if ($try -ge 3) { throw }; Start-Sleep 3 }
  }
  if ($hash -and (Get-FileHash $target -Algorithm SHA256).Hash -ne $hash) { throw "The download changed and was not used: $url" }
}
function Shortcut($path, $target, $arguments, $icon) {
  $link = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
  $link.TargetPath = $target; $link.Arguments = $arguments; $link.IconLocation = $icon
  $link.WorkingDirectory = $Home_; $link.Save()
}

try {
  New-Item -ItemType Directory -Force $Temp, $Home_, $Work | Out-Null

  # The older window would listen and answer too.
  if (Get-Process DEUS -ErrorAction SilentlyContinue) {
    for ($try = 1; $try -le 5 -and (Get-Process DEUS -ErrorAction SilentlyContinue); $try++) {
      Tell "דאוס פתוח. סגור אותו: לחיצה ימנית על הסמל שלו ליד השעון, ואז יציאה. אחר כך לחץ אישור."
      if (-not $Quiet) { Start-Sleep 2 }
    }
    if (Get-Process DEUS -ErrorAction SilentlyContinue) { throw 'DEUS is still open. Close it and run this again.' }
  }

  Say 1 'Python (private copy)'
  $python = Join-Path $Home_ 'python\pythonw.exe'
  # A Deus who is awake holds his files. First whoever keeps him alive.
  foreach ($part in 'watch.py', '') {
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
      Where-Object { $_.ExecutablePath -like "$Home_\python\*" -and "$($_.CommandLine)" -like "*$part*" } |
      ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  }
  Start-Sleep 1
  if (-not (Test-Path $python)) {
    $zip = Join-Path $Temp 'python.zip'
    Fetch $PythonUrl $zip $PythonHash
    Expand-Archive $zip (Join-Path $Home_ 'python') -Force
  }

  Say 2 'Deus himself'
  foreach ($file in $Files) {
    $copy = Join-Path $Temp ($file -replace '/', '_')
    if ($Source) { Copy-Item (Join-Path $Source $file) $copy } else { Fetch "$Raw/$file" $copy }
    $target = if ($file -like 'skills/*') { Join-Path $Work ('.claude\' + $file) } else { Join-Path $Home_ $file }
    New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
    Move-Item $copy $target -Force
  }

  Say 3 'Claude Code'
  $claude = Join-Path $env:USERPROFILE '.local\bin\claude.exe'
  if (-not (Test-Path $claude)) {
    $found = Get-Command claude -ErrorAction SilentlyContinue
    if ($found) { $claude = $found.Source }
    else {
      $script = Join-Path $Temp 'claude.ps1'
      Fetch 'https://claude.ai/install.ps1' $script
      & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $script | Out-Host
      if (-not (Test-Path $claude)) { throw 'Claude Code was not installed.' }
    }
  }
  elseif (-not $Quiet) { & $claude update | Out-Host }   # Opening the conversation in the app needs a recent version.

  Say 4 'Shortcuts'
  $start = '"' + (Join-Path $Home_ 'body\watch.py') + '"'
  $icon = Join-Path $Home_ 'body\deus.ico'
  # A .lnk saved through WScript.Shell loses a Hebrew name on some systems, so it is renamed afterwards.
  $link = Join-Path $Temp 'deus.lnk'
  Shortcut $link $python $start $icon
  $desktop = [Environment]::GetFolderPath('Desktop')
  Copy-Item $link (Join-Path $desktop 'דאוס.lnk') -Force
  # He starts with Windows, quietly.
  $startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'דאוס.lnk'
  if (Test-Path $startup) { Remove-Item $startup }
  $run = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
  if (-not (Test-Path $run)) { New-Item $run -Force | Out-Null }
  Set-ItemProperty $run 'Deus' "`"$python`" $start --quiet"
  if (Test-Path $Deus) {   # The older window stays, for a rainy day.
    $link0 = Join-Path $Temp 'old.lnk'
    Shortcut $link0 $Deus '' "$Deus,0"
    Copy-Item $link0 (Join-Path $desktop 'דאוס הישן.lnk') -Force
  }
  $link2 = Join-Path $Temp 'login.lnk'
  Shortcut $link2 $claude 'auth login' $icon
  Copy-Item $link2 (Join-Path $desktop 'חיבור דאוס.lnk') -Force

  $link3 = Join-Path $Temp 'check.lnk'
  Shortcut $link3 (Join-Path $Home_ 'python\python.exe') ('"' + (Join-Path $Home_ 'core\setup_me.py') + '" --then-start') $icon
  Copy-Item $link3 (Join-Path $desktop 'בדיקת דאוס.lnk') -Force

  $link4 = Join-Path $Temp 'talk.lnk'
  Shortcut $link4 $python ('"' + (Join-Path $Home_ 'core\open_talk.py') + '"') $icon
  Copy-Item $link4 (Join-Path $desktop 'השיחה עם דאוס.lnk') -Force

  if (-not $Quiet) {
    & $claude auth status *> $null
    if ($LASTEXITCODE) {
      Tell "כמעט סיימנו.`n`nעכשיו ייפתח הדפדפן. התחבר שם לחשבון Claude שלך. ככה דאוס מקבל את המוח ואת כל מה שכבר חיברת אליו, כמו מייל ויומן."
      & $claude auth login
    }
  }

  Say 5 'Memory, ears, voice and eye'
  $options = '"' + (Join-Path $Home_ 'core\setup_me.py') + '"'
  if ($Quiet) { $options += ' --quiet' }
  # Not through the pipeline, which would hold the progress line back until the end.
  $run = Start-Process (Join-Path $Home_ 'python\python.exe') $options -NoNewWindow -Wait -PassThru
  if ($run.ExitCode) { throw 'The last step did not finish. Run this again, and it goes on from the same place.' }
  Start-Process $python $start
  Write-Host 'Deus is ready.' -ForegroundColor Green
}
catch {
  Write-Host "Stopped: $_" -ForegroundColor Red
  Tell "ההתקנה נעצרה. צלם את החלון הכחול ושלח ל-Claude:`n`n$_"
  if ($Quiet) { throw }
}
finally { Remove-Item $Temp -Recurse -Force -ErrorAction SilentlyContinue }
}
