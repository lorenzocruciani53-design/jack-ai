# Il gestionale di una tipografia: i lavori in una tabella e una scheda per ognuno. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$o = [char]0xF2
$lavori = [ordered]@{
    'T-301' = @{ cliente = 'Farmacia Aurora'; cosaStampa = 'Volantini'; consegna = '08/01/2027'; copie = '300'; acconto = $false; note = 'carta riciclata' }
    'T-302' = @{ cliente = 'Bar Sole'; cosaStampa = 'Menu'; consegna = '11/01/2027'; copie = '500'; acconto = $true; note = '' }
    'T-303' = @{ cliente = 'Bar Solari'; cosaStampa = 'Tovagliette'; consegna = '12/01/2027'; copie = '500'; acconto = $false; note = '' }
    'T-304' = @{ cliente = "Scuola di danza Mir$o"; cosaStampa = 'Manifesti'; consegna = '15/01/2027'; copie = '200'; acconto = $false; note = 'formato A3' }
    'T-305' = @{ cliente = 'Autofficina Pace'; cosaStampa = 'Biglietti da visita'; consegna = '18/01/2027'; copie = '1000'; acconto = $false; note = '' }
    'T-306' = @{ cliente = 'Fioreria Lilla'; cosaStampa = 'Cartoline'; consegna = '20/01/2027'; copie = '250'; acconto = $true; note = '' }
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Tipografia Verdolini - Lavori in corso'; $f.Size = New-Object Drawing.Size 1040, 560; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
$col = @('Lavoro', 'Cliente', 'Stampa', 'Consegna', 'Copie', 'Acconto', 'Note'); $lar = @(80, 220, 160, 120, 80, 90, 200)
for ($n = 0; $n -lt $col.Count; $n++) { [void]$elenco.Columns.Add($col[$n], $lar[$n]) }
function Riempi {
    $elenco.Items.Clear()
    foreach ($k in $lavori.Keys) {
        $a = $lavori[$k]; $si = 'no'; if ($a.acconto) { $si = 'pagato' }
        [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($k, $a.cliente, $a.cosaStampa, $a.consegna, $a.copie, $si, $a.note))))
    }
}
function Scheda {
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un lavoro.', 'Tipografia', 'OK', 'Warning'); return }
    $k = $elenco.SelectedItems[0].Text; $a = $lavori[$k]
    $d = New-Object Windows.Forms.Form
    $d.Text = "Lavoro $k"; $d.ClientSize = New-Object Drawing.Size 440, 330; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($a.cliente) - $($a.cosaStampa)"; $chi.SetBounds(20, 14, 400, 24); $d.Controls.Add($chi)
    $y = 52
    foreach ($t in 'Consegna', 'Copie', 'Acconto', 'Note') { $l = New-Object Windows.Forms.Label; $l.Text = $t; $l.SetBounds(20, ($y + 3), 120, 24); $d.Controls.Add($l); $y += 46 }
    $consegna = New-Object Windows.Forms.TextBox; $consegna.SetBounds(150, 52, 180, 28); $consegna.Text = $a.consegna
    $copie = New-Object Windows.Forms.TextBox; $copie.SetBounds(150, 98, 100, 28); $copie.Text = $a.copie
    $acconto = New-Object Windows.Forms.CheckBox; $acconto.Text = 'Acconto pagato'; $acconto.SetBounds(150, 144, 220, 28); $acconto.Checked = $a.acconto
    $note = New-Object Windows.Forms.TextBox; $note.SetBounds(150, 190, 260, 28); $note.Text = $a.note
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva modifiche'; $ok.SetBounds(130, 270, 160, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(300, 270, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $a.consegna = $consegna.Text.Trim(); $a.copie = $copie.Text.Trim(); $a.acconto = $acconto.Checked; $a.note = $note.Text.Trim()
        Segna 'salvato' @{ lavoro = $k; consegna = $a.consegna; copie = $a.copie; acconto = $a.acconto; note = $a.note }
        Riempi; $d.Close()
    })
    $d.Controls.AddRange(@($consegna, $copie, $acconto, $note, $ok, $no))
    [void]$d.ShowDialog($f)
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Modifica lavoro...'; $apri.SetBounds(12, 10, 190, 36); $apri.Add_Click({ Scheda })
$basso.Controls.Add($apri)
$elenco.Add_DoubleClick({ Scheda })
$f.Controls.Add($elenco); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
