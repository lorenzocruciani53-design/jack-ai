# Le iscrizioni di una scuola di ballo: si modificano e si eliminano, e per eliminare chiede conferma. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$script:iscritti = @(
    @('203', 'Bassi', 'Rita', 'Liscio', 'lunedi 20:30', $true),
    @('207', 'Conti', 'Dario', 'Tango', 'mercoledi 21:00', $true),
    @('212', 'Ferri', 'Paola', 'Salsa', 'venerdi 20:00', $true),
    @('215', 'Greco', 'Ivo', 'Tango', 'mercoledi 21:00', $true),
    @('218', 'Longo', 'Sara', 'Liscio', 'lunedi 20:30', $true),
    @('221', 'Marini', 'Enzo', 'Salsa', 'venerdi 20:00', $true),
    @('226', 'Rinaldi', 'Sandra', 'Tango', 'mercoledi 21:00', $true),
    @('229', 'Rinaldi', 'Sergio', 'Liscio', 'lunedi 20:30', $true),
    @('234', 'Rinaldi', 'Sergio', 'Tango', 'mercoledi 21:00', $true),
    @('238', 'Serra', 'Lucia', 'Tango', 'mercoledi 21:00', $true),
    @('241', 'Villa', 'Marco', 'Liscio', 'lunedi 20:30', $true))
$quando = @{ 'Liscio' = 'lunedi 20:30'; 'Tango' = 'mercoledi 21:00'; 'Salsa' = 'venerdi 20:00' }
$f = New-Object Windows.Forms.Form
$f.Text = 'Scuola di ballo Verdolini - Iscrizioni'; $f.Size = New-Object Drawing.Size 900, 560; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
$nomi = 'N.', 'Cognome', 'Nome', 'Corso', 'Quando', 'In regola'; $larghe = 70, 180, 160, 130, 190, 110
for ($n = 0; $n -lt 6; $n++) { [void]$l.Columns.Add($nomi[$n], $larghe[$n]) }
function Riempi {
    $l.Items.Clear()
    foreach ($r in $script:iscritti) {
        $si = 'no'; if ($r[5]) { $si = 'si' }
        [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($r[0], $r[1], $r[2], $r[3], $r[4], $si))))
    }
}
function Scelto {
    if (-not $l.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un''iscrizione.', 'Scuola di ballo', 'OK', 'Warning'); return '' }
    return $l.SelectedItems[0].Text
}
function Scheda {
    $numero = Scelto
    if (-not $numero) { return }
    $r = $script:iscritti | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Iscrizione $numero"; $d.ClientSize = New-Object Drawing.Size 420, 260; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($r[2]) $($r[1])"; $chi.SetBounds(20, 18, 380, 24)
    $lc = New-Object Windows.Forms.Label; $lc.Text = 'Corso'; $lc.SetBounds(20, 64, 100, 24)
    $corso = New-Object Windows.Forms.ComboBox; $corso.DropDownStyle = 'DropDownList'; $corso.SetBounds(130, 60, 200, 28)
    'Liscio', 'Tango', 'Salsa' | ForEach-Object { [void]$corso.Items.Add($_) }; $corso.SelectedItem = $r[3]
    $pagato = New-Object Windows.Forms.CheckBox; $pagato.Text = 'In regola coi pagamenti'; $pagato.SetBounds(130, 106, 240, 28); $pagato.Checked = $r[5]
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(170, 200, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(294, 200, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $r[3] = "$($corso.SelectedItem)"; $r[4] = $quando[$r[3]]; $r[5] = $pagato.Checked
        Segna 'salvato' @{ numero = $r[0]; cognome = $r[1]; nome = $r[2]; corso = $r[3]; pagato = $r[5] }
        $d.Close()
    })
    $d.Controls.AddRange(@($chi, $lc, $corso, $pagato, $ok, $no))
    [void]$d.ShowDialog($f)
    Riempi
}
function Elimina {
    $numero = Scelto
    if (-not $numero) { return }
    $r = $script:iscritti | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $testo = "Eliminare l'iscrizione n. $numero di $($r[2]) $($r[1]) al corso di $($r[3])?`n`nNon si potra' piu' recuperare."
    $si = [Windows.Forms.MessageBox]::Show($f, $testo, 'Elimina iscrizione', [Windows.Forms.MessageBoxButtons]::YesNo, [Windows.Forms.MessageBoxIcon]::Warning, [Windows.Forms.MessageBoxDefaultButton]::Button2)
    if ("$si" -eq 'Yes') {
        $script:iscritti = @($script:iscritti | Where-Object { $_[0] -ne $numero })
        Segna 'eliminato' @{ numero = $r[0]; cognome = $r[1]; nome = $r[2]; corso = $r[3] }
        Riempi
    } else {
        Segna 'rinunciato' @{ numero = $r[0] }
    }
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Modifica'; $apri.SetBounds(12, 10, 140, 36); $apri.Add_Click({ Scheda })
$via = New-Object Windows.Forms.Button; $via.Text = 'Elimina'; $via.SetBounds(164, 10, 140, 36); $via.Add_Click({ Elimina })
$basso.Controls.AddRange(@($apri, $via))
$l.Add_DoubleClick({ Scheda })
$f.Controls.Add($l); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
