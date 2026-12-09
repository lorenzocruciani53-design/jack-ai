# Crea l'icona "Jack" sul desktop e nel menu Start. Lanciato da installa_jack.bat.
param([Parameter(Mandatory = $true)][string]$Radice)
$ws = New-Object -ComObject WScript.Shell
$pyw = Join-Path $Radice ".venv\Scripts\pythonw.exe"
$cartelle = @([Environment]::GetFolderPath('Desktop'), (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'))
foreach ($cartella in $cartelle) {
  if (-not (Test-Path $cartella)) { continue }
  $l = $ws.CreateShortcut((Join-Path $cartella 'Jack.lnk'))
  $l.TargetPath = $pyw
  $l.Arguments = '"' + (Join-Path $Radice 'scripts\app_jack.py') + '"'
  $l.WorkingDirectory = $Radice
  $l.IconLocation = (Join-Path $Radice 'static\icons\jack.ico')
  $l.Description = 'Jack'
  $l.Save()
  Write-Host "Collegamento creato in $cartella"
}
