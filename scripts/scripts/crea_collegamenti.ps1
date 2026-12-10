# Crea l'icona "Jack" sul desktop e nel menu Start. Lanciato da installa_jack.bat.
# Con -SoloEsistenti aggiorna solo i collegamenti gia' presenti (lo fa app_jack.py dopo un
# aggiornamento che cambia l'icona), senza ricrearne uno che hai cancellato.
param(
  [Parameter(Mandatory = $true)][string]$Radice,
  [string]$Icona = '',
  [switch]$SoloEsistenti
)

# Scrive nel collegamento lo stesso identificativo che usa la finestra di Jack (app_jack.py):
# cosi' Windows mette la finestra aperta sotto l'icona di Jack, anche se l'hai fissata sulla barra.
$IdApp = 'Jack.Assistente'
Add-Type -ErrorAction SilentlyContinue -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class JackCollegamento {
  [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CShellLink {}
  [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("0000010b-0000-0000-C000-000000000046")]
  interface IPersistFile {
    void GetClassID(out Guid c);
    [PreserveSig] int IsDirty();
    void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint modo);
    void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool ricorda);
    void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f);
    void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f);
  }
  [StructLayout(LayoutKind.Sequential, Pack = 4)] struct PROPERTYKEY { public Guid fmtid; public uint pid; }
  [StructLayout(LayoutKind.Explicit)] struct PROPVARIANT {
    [FieldOffset(0)] public ushort vt;
    [FieldOffset(8)] public IntPtr p;
    [FieldOffset(16)] public IntPtr riserva;
  }
  [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99")]
  interface IPropertyStore {
    void GetCount(out uint c);
    void GetAt(uint i, out PROPERTYKEY k);
    void GetValue(ref PROPERTYKEY k, out PROPVARIANT v);
    void SetValue(ref PROPERTYKEY k, ref PROPVARIANT v);
    void Commit();
  }
  public static void ImpostaId(string collegamento, string id) {
    var link = new CShellLink();
    var file = (IPersistFile)link;
    file.Load(collegamento, 2);  // lettura e scrittura
    var k = new PROPERTYKEY { fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 };  // System.AppUserModel.ID
    var v = new PROPVARIANT { vt = 31, p = Marshal.StringToCoTaskMemUni(id) };  // VT_LPWSTR
    try {
      var proprieta = (IPropertyStore)link;
      proprieta.SetValue(ref k, ref v);
      proprieta.Commit();
      file.Save(collegamento, true);
    } finally {
      Marshal.FreeCoTaskMem(v.p);
    }
  }
}
'@

if (-not $Icona -or -not (Test-Path $Icona)) { $Icona = Join-Path $Radice 'static\icons\jack.ico' }
$ws = New-Object -ComObject WScript.Shell
$pyw = Join-Path $Radice ".venv\Scripts\pythonw.exe"
$cartelle = @([Environment]::GetFolderPath('Desktop'), (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'))
foreach ($cartella in $cartelle) {
  if (-not (Test-Path $cartella)) { continue }
  $percorso = Join-Path $cartella 'Jack.lnk'
  if ($SoloEsistenti -and -not (Test-Path $percorso)) { continue }
  $l = $ws.CreateShortcut($percorso)
  $l.TargetPath = $pyw
  $l.Arguments = '"' + (Join-Path $Radice 'scripts\app_jack.py') + '"'
  $l.WorkingDirectory = $Radice
  $l.IconLocation = $Icona
  $l.Description = 'Jack'
  $l.Save()
  try { [JackCollegamento]::ImpostaId($percorso, $IdApp) } catch { Write-Host "Identificativo non impostato: $_" }
  Write-Host "Collegamento pronto in $cartella"
}

# Windows tiene in memoria le icone vecchie: gli chiediamo di rileggerle.
$ie4 = Join-Path $env:WINDIR 'System32\ie4uinit.exe'
if (Test-Path $ie4) { & $ie4 -show 2>$null }
