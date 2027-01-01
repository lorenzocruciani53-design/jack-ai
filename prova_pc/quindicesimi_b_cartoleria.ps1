# Il magazzino di una cartoleria: l'elenco resta vuoto finche' non si cerca un codice. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$script:articoli = @(
    @('CT-101', 'Quaderno a quadretti A4', 62, 20, 'A1'),
    @('CT-118', 'Quaderno a righe A4', 17, 25, 'A1'),
    @('CT-142', 'Blocco da disegno', 30, 10, 'A2'),
    @('CT-205', 'Penna a sfera blu', 8, 30, 'B1'),
    @('CT-205R', 'Penna a sfera rossa', 31, 15, 'B1'),
    @('CT-230', 'Matite colorate, scatola da 12', 12, 10, 'B2'),
    @('CT-305', 'Colla stick', 5, 10, 'B3'),
    @('CT-355', 'Colla vinilica', 9, 5, 'B3'),
    @('CT-410', 'Buste bianche, pacco da 50', 44, 20, 'C1'),
    @('CT-503', 'Nastro da pacchi', 3, 5, 'C2'),
    @('CT-530', 'Nastro adesivo', 22, 10, 'C2'))
$f = New-Object Windows.Forms.Form
$f.Text = 'Cartoleria Verdolini - Magazzino'; $f.Size = New-Object Drawing.Size 900, 540; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
$nomi = 'Codice', 'Articolo', 'Giacenza', 'Scorta minima', 'Scaffale'; $larghe = 120, 320, 110, 140, 110
for ($n = 0; $n -lt 5; $n++) { [void]$l.Columns.Add($nomi[$n], $larghe[$n]) }
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 56
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Codice articolo'; $e1.SetBounds(12, 17, 120, 24)
$cerca = New-Object Windows.Forms.TextBox; $cerca.SetBounds(138, 14, 180, 28)
$vai = New-Object Windows.Forms.Button; $vai.Text = 'Cerca'; $vai.SetBounds(330, 10, 110, 36)
$esito = New-Object Windows.Forms.Label; $esito.Text = 'Scrivi un codice e premi Cerca.'; $esito.SetBounds(456, 17, 420, 24)
$alto.Controls.AddRange(@($e1, $cerca, $vai, $esito))
$script:ultima = ''
function Mostra {
    $l.Items.Clear()
    if ($script:ultima.Length -lt 4) { $esito.Text = 'Scrivi il codice intero, per esempio CT-101.'; return }
    foreach ($r in $script:articoli) {
        if ($r[0].StartsWith($script:ultima)) { [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($r[0], $r[1], "$($r[2])", "$($r[3])", $r[4])))) }
    }
    if ($l.Items.Count) { $esito.Text = "Trovati: $($l.Items.Count)" } else { $esito.Text = "Nessun articolo con il codice $($script:ultima)." }
}
function Cerca {
    $script:ultima = $cerca.Text.Trim().ToUpper()
    Segna 'cercato' @{ testo = $script:ultima }
    Mostra
}
function Scheda {
    if (-not $l.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un articolo.', 'Magazzino', 'OK', 'Warning'); return }
    $codice = $l.SelectedItems[0].Text
    $r = $script:articoli | Where-Object { $_[0] -eq $codice } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Scheda $codice"; $d.ClientSize = New-Object Drawing.Size 420, 280; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $che = New-Object Windows.Forms.Label; $che.Text = "$codice - $($r[1])"; $che.SetBounds(20, 18, 380, 24)
    $lg = New-Object Windows.Forms.Label; $lg.Text = 'Giacenza'; $lg.SetBounds(20, 64, 130, 24)
    $quanti = New-Object Windows.Forms.NumericUpDown; $quanti.Maximum = 9999; $quanti.SetBounds(160, 60, 110, 28); $quanti.Value = $r[2]
    $lm = New-Object Windows.Forms.Label; $lm.Text = 'Scorta minima'; $lm.SetBounds(20, 108, 130, 24)
    $minima = New-Object Windows.Forms.NumericUpDown; $minima.Maximum = 9999; $minima.SetBounds(160, 104, 110, 28); $minima.Value = $r[3]
    $ls = New-Object Windows.Forms.Label; $ls.Text = 'Scaffale'; $ls.SetBounds(20, 152, 130, 24)
    $dove = New-Object Windows.Forms.TextBox; $dove.Text = $r[4]; $dove.SetBounds(160, 148, 110, 28)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(170, 222, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(294, 222, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $r[2] = [int]$quanti.Value; $r[3] = [int]$minima.Value; $r[4] = $dove.Text.Trim()
        Segna 'salvato' @{ codice = $r[0]; giacenza = "$($r[2])"; minima = "$($r[3])"; scaffale = $r[4] }
        $d.Close()
    })
    $d.Controls.AddRange(@($che, $lg, $quanti, $lm, $minima, $ls, $dove, $ok, $no))
    [void]$d.ShowDialog($f)
    Mostra
}
function Nuovo {
    $d = New-Object Windows.Forms.Form
    $d.Text = 'Nuovo articolo'; $d.ClientSize = New-Object Drawing.Size 420, 240; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $lc = New-Object Windows.Forms.Label; $lc.Text = 'Codice'; $lc.SetBounds(20, 24, 130, 24)
    $cod = New-Object Windows.Forms.TextBox; $cod.SetBounds(160, 20, 150, 28)
    $la = New-Object Windows.Forms.Label; $la.Text = 'Articolo'; $la.SetBounds(20, 68, 130, 24)
    $art = New-Object Windows.Forms.TextBox; $art.SetBounds(160, 64, 240, 28)
    $lg = New-Object Windows.Forms.Label; $lg.Text = 'Giacenza'; $lg.SetBounds(20, 112, 130, 24)
    $quanti = New-Object Windows.Forms.NumericUpDown; $quanti.Maximum = 9999; $quanti.SetBounds(160, 108, 110, 28)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Crea'; $ok.SetBounds(170, 182, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(294, 182, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $k = $cod.Text.Trim().ToUpper()
        if (-not $k) { [void][Windows.Forms.MessageBox]::Show($d, 'Manca il codice.', 'Nuovo articolo', 'OK', 'Warning'); return }
        $script:articoli += , @($k, $art.Text.Trim(), [int]$quanti.Value, 0, '')
        Segna 'creato' @{ codice = $k; articolo = $art.Text.Trim(); giacenza = "$([int]$quanti.Value)" }
        $d.Close()
    })
    $d.Controls.AddRange(@($lc, $cod, $la, $art, $lg, $quanti, $ok, $no))
    [void]$d.ShowDialog($f)
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri scheda'; $apri.SetBounds(12, 10, 150, 36); $apri.Add_Click({ Scheda })
$nuovo = New-Object Windows.Forms.Button; $nuovo.Text = 'Nuovo articolo'; $nuovo.SetBounds(174, 10, 160, 36); $nuovo.Add_Click({ Nuovo })
$basso.Controls.AddRange(@($apri, $nuovo))
$vai.Add_Click({ Cerca })
$f.AcceptButton = $vai
$l.Add_DoubleClick({ Scheda })
$f.Controls.Add($l); $f.Controls.Add($alto); $f.Controls.Add($basso)
$f.Add_Shown({ $f.Activate(); [void]$cerca.Focus(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
