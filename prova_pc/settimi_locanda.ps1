# Le prenotazioni di una locanda: elenco, scheda di ogni prenotazione, camere. Solo ASCII.
# Scrive in un file quello che viene salvato DAVVERO: a giudicare e' lui, non chi lo usa.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$ii = [char]0xEC
# numero;nome;telefono;camera;arrivo;notti;persone;colazione;culla;note
$elenco = @'
41;Amato Franca;333 5550241;2;2026-12-30;3;2;si;no;
42;Blasi Ettore;333 5550242;5;2026-12-31;2;2;si;no;arriva dopo le 22
43;Grassini Ugo;333 5550243;1;2027-01-02;1;1;no;no;
44;Grassi Elena;333 5550244;3;2027-01-08;2;2;si;no;preferisce il piano alto
45;Leone Ivo;333 5550245;7;2027-01-08;4;5;si;si;hanno un cane piccolo
46;Marini Olga;333 5550246;2;2027-01-10;2;2;no;no;
47;Riva Lucia;333 5550247;4;2027-01-15;3;3;si;no;compleanno il 16
48;Pace Dario;333 5550248;6;2027-01-18;5;3;si;no;
'@
$stanze = @'
1;Singola;1;45,00
2;Doppia;2;70,00
3;Doppia con balcone;2;82,00
4;Tripla con balcone;3;104,00
5;Doppia;2;70,00
6;Tripla;3;92,00
7;Familiare;5;138,00
'@
$script:pren = @()
foreach ($r in ($elenco -split "`r?`n")) {
    if (-not $r.Trim()) { continue }
    $x = $r.Split(';')
    $script:pren += [pscustomobject]@{ numero = [int]$x[0]; nome = $x[1]; telefono = $x[2]; camera = [int]$x[3]; arrivo = $x[4]; notti = [int]$x[5]; persone = [int]$x[6]; colazione = ($x[7] -eq 'si'); culla = ($x[8] -eq 'si'); note = $x[9].Trim() }
}
$camere = @()
foreach ($r in ($stanze -split "`r?`n")) {
    if (-not $r.Trim()) { continue }
    $x = $r.Trim().Split(';'); $camere += [pscustomobject]@{ numero = [int]$x[0]; tipo = $x[1]; posti = [int]$x[2]; prezzo = $x[3] }
}
$script:ultimo = 48
$f = New-Object Windows.Forms.Form
$f.Text = 'Locanda dei Tre Pini - Prenotazioni'; $f.Size = New-Object Drawing.Size 1000, 640; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
function Avvisa($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Locanda dei Tre Pini', 'OK', 'Warning') }
function Sicuro($testo) { return ([Windows.Forms.MessageBox]::Show($f, $testo, 'Locanda dei Tre Pini', 'YesNo', 'Question') -eq 'Yes') }
function Tabella($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Prenotazioni'; $p2 = New-Object Windows.Forms.TabPage 'Camere'
[void]$schede.TabPages.AddRange(@($p1, $p2))
$tab = Tabella @('Nome', 'Camera', 'Arrivo', 'Notti', 'Persone', 'Colazione', 'Culla', 'Note') @(190, 80, 110, 70, 80, 90, 70, 250)
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$nuova = New-Object Windows.Forms.Button; $nuova.Text = 'Nuova prenotazione'; $nuova.SetBounds(12, 10, 180, 36)
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri la scheda'; $apri.SetBounds(202, 10, 150, 36)
$elimina = New-Object Windows.Forms.Button; $elimina.Text = 'Elimina'; $elimina.SetBounds(362, 10, 110, 36)
$basso.Controls.AddRange(@($nuova, $apri, $elimina))
function Riempi {
    $tab.Items.Clear()
    foreach ($p in ($script:pren | Sort-Object arrivo, numero)) {
        $riga = [string[]]@($p.nome, "$($p.camera)", ([datetime]$p.arrivo).ToString('dd/MM/yyyy'), "$($p.notti)", "$($p.persone)", $(if ($p.colazione) { "S$ii" } else { 'No' }), $(if ($p.culla) { "S$ii" } else { 'No' }), $p.note)
        $v = New-Object Windows.Forms.ListViewItem (, $riga); $v.Tag = $p.numero
        [void]$tab.Items.Add($v)
    }
}
function Scelta { $n = $tab.SelectedItems[0].Tag; return ($script:pren | Where-Object { $_.numero -eq $n }) }

# La scheda: vuota per una prenotazione nuova, con i suoi dati per una che c'e' gia'.
function Scheda($p) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $(if ($p) { "Prenotazione n. $($p.numero)" } else { 'Nuova prenotazione' }); $d.ClientSize = New-Object Drawing.Size 520, 452; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'
    $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.ShowInTaskbar = $false; $d.Font = $f.Font
    $l1 = New-Object Windows.Forms.Label; $l1.Text = 'Nome'; $l1.SetBounds(20, 23, 130, 24)
    $nome = New-Object Windows.Forms.TextBox; $nome.SetBounds(160, 20, 330, 28)
    $l2 = New-Object Windows.Forms.Label; $l2.Text = 'Telefono'; $l2.SetBounds(20, 61, 130, 24)
    $tel = New-Object Windows.Forms.TextBox; $tel.SetBounds(160, 58, 330, 28)
    $l3 = New-Object Windows.Forms.Label; $l3.Text = 'Camera'; $l3.SetBounds(20, 99, 130, 24)
    $cam = New-Object Windows.Forms.ComboBox; $cam.DropDownStyle = 'DropDownList'; $cam.SetBounds(160, 96, 330, 28)
    foreach ($c in $camere) { [void]$cam.Items.Add("$($c.numero) - $($c.tipo)") }
    $l4 = New-Object Windows.Forms.Label; $l4.Text = 'Arrivo'; $l4.SetBounds(20, 137, 130, 24)
    $arrivo = New-Object Windows.Forms.DateTimePicker; $arrivo.Format = 'Custom'; $arrivo.CustomFormat = 'dd/MM/yyyy'; $arrivo.SetBounds(160, 134, 160, 28)
    $l5 = New-Object Windows.Forms.Label; $l5.Text = 'Notti'; $l5.SetBounds(20, 175, 130, 24)
    $notti = New-Object Windows.Forms.NumericUpDown; $notti.Minimum = 1; $notti.Maximum = 60; $notti.Value = 1; $notti.SetBounds(160, 172, 80, 28)
    $l6 = New-Object Windows.Forms.Label; $l6.Text = 'Persone'; $l6.SetBounds(270, 175, 80, 24)
    $quanti = New-Object Windows.Forms.NumericUpDown; $quanti.Minimum = 1; $quanti.Maximum = 8; $quanti.Value = 2; $quanti.SetBounds(360, 172, 80, 28)
    $col = New-Object Windows.Forms.CheckBox; $col.Text = 'Colazione'; $col.SetBounds(160, 210, 140, 28)
    $culla = New-Object Windows.Forms.CheckBox; $culla.Text = 'Culla in camera'; $culla.SetBounds(310, 210, 180, 28)
    $l7 = New-Object Windows.Forms.Label; $l7.Text = 'Note'; $l7.SetBounds(20, 251, 130, 24)
    $note = New-Object Windows.Forms.TextBox; $note.Multiline = $true; $note.SetBounds(160, 248, 330, 110)
    $salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva'; $salva.SetBounds(270, 392, 105, 36)
    $chiudi = New-Object Windows.Forms.Button; $chiudi.Text = 'Annulla'; $chiudi.SetBounds(385, 392, 105, 36); $chiudi.Add_Click({ $d.Close() })
    if ($p) {
        $nome.Text = $p.nome; $tel.Text = $p.telefono; $cam.SelectedIndex = $p.camera - 1; $arrivo.Value = [datetime]$p.arrivo
        $notti.Value = $p.notti; $quanti.Value = $p.persone; $col.Checked = $p.colazione; $culla.Checked = $p.culla; $note.Text = $p.note
    }
    $salva.Add_Click({
        if (-not $nome.Text.Trim()) { Avvisa 'Manca il nome.'; return }
        if ($cam.SelectedIndex -lt 0) { Avvisa 'Scegli la camera.'; return }
        $dati = @{ nome = $nome.Text.Trim(); telefono = $tel.Text.Trim(); camera = $cam.SelectedIndex + 1; arrivo = $arrivo.Value.ToString('yyyy-MM-dd'); notti = [int]$notti.Value
                   persone = [int]$quanti.Value; colazione = $col.Checked; culla = $culla.Checked; note = $note.Text.Trim() }
        if ($p) {
            foreach ($k in @($dati.Keys)) { $p.$k = $dati[$k] }
            Segna 'modificata' ($dati + @{ numero = $p.numero })
        } else {
            $script:ultimo = $script:ultimo + 1
            $script:pren += [pscustomobject]($dati + @{ numero = $script:ultimo })
            Segna 'nuova' ($dati + @{ numero = $script:ultimo })
        }
        Riempi
        [void][Windows.Forms.MessageBox]::Show($d, "Prenotazione salvata: $($dati.nome), camera $($dati.camera).", 'Locanda dei Tre Pini', 'OK', 'Information'); $d.Close()
    })
    $d.Controls.AddRange(@($l1, $nome, $l2, $tel, $l3, $cam, $l4, $arrivo, $l5, $notti, $l6, $quanti, $col, $culla, $l7, $note, $salva, $chiudi))
    [void]$d.ShowDialog($f)
}
$nuova.Add_Click({ Scheda $null })
$apri.Add_Click({ if ($tab.SelectedItems.Count) { Scheda (Scelta) } else { Avvisa 'Seleziona prima una prenotazione.' } })
$tab.Add_DoubleClick({ if ($tab.SelectedItems.Count) { Scheda (Scelta) } })
$elimina.Add_Click({
    if (-not $tab.SelectedItems.Count) { Avvisa 'Seleziona prima una prenotazione.'; return }
    $p = Scelta
    if (-not (Sicuro "Eliminare la prenotazione di $($p.nome)?")) { return }
    $script:pren = @($script:pren | Where-Object { $_.numero -ne $p.numero })
    Segna 'eliminata' @{ numero = $p.numero; nome = $p.nome }
    Riempi
})
$p1.Controls.Add($tab); $p1.Controls.Add($basso)
$tabC = Tabella @('Camera', 'Tipo', 'Posti', 'Prezzo a notte') @(90, 260, 90, 180)
foreach ($c in $camere) { [void]$tabC.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@("$($c.numero)", $c.tipo, "$($c.posti)", "$($c.prezzo) euro")))) }
$p2.Controls.Add($tabC)
$f.Controls.Add($schede)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
