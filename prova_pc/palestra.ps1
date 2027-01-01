# Il programma di una palestra: iscritti, corsi, cassa, rinnovo dell'abbonamento. Jack non l'ha mai visto. Solo ASCII.
# Scrive in un file quello che succede DAVVERO: a giudicare e' lui, non Jack.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$i = [char]0xEC
$iscritti = @(
    @('0012', 'Alberto Mancini', '03/02/2027', 'Annuale'), @('0017', 'Bruno Testa', '15/01/2027', 'Mensile'), @('0021', 'Carla Fontana', '28/12/2026', 'Trimestrale'),
    @('0022', 'Carla Fontani', '12/01/2027', 'Mensile'), @('0029', 'Dario Pace', '30/06/2027', 'Annuale'), @('0034', 'Elena Grassi', '09/01/2027', 'Mensile'),
    @('0038', 'Fabio Longo', '21/03/2027', 'Semestrale'), @('0041', 'Giulia Serra', '05/01/2027', 'Mensile'), @('0046', 'Ivan Costa', '17/02/2027', 'Trimestrale'), @('0053', 'Lucia Riva', '31/12/2026', 'Mensile'))
$corsi = @(
    @('Pilates', "Luned$i", '18:00', 'Paolo Fabbri', 'Sala 1'), @('Yoga', "Luned$i", '18:30', 'Paolo Fabbri', 'Sala 2'), @('Spinning', "Marted$i", '19:00', 'Ivo Leone', 'Sala 3'),
    @('Pilates', "Gioved$i", '18:00', 'Marta Serra', 'Sala 1'), @('Yoga', "Gioved$i", '19:15', 'Marta Serra', 'Sala 2'), @('Spinning', "Venerd$i", '20:00', 'Ivo Leone', 'Sala 3'), @('Yoga', 'Sabato', '10:00', 'Rita Bassi', 'Sala 2'))
$f = New-Object Windows.Forms.Form
$f.Text = 'FitLago - Gestione palestra'; $f.Size = New-Object Drawing.Size 980, 640; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Iscritti'; $p2 = New-Object Windows.Forms.TabPage 'Corsi'; $p3 = New-Object Windows.Forms.TabPage 'Cassa'
[void]$schede.TabPages.AddRange(@($p1, $p2, $p3))
function Elenco($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
$elenco = Elenco @('Tessera', 'Nome', 'Scadenza', 'Tipo') @(110, 300, 160, 180)
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 52
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Cognome'; $e1.SetBounds(12, 15, 80, 24)
$filtro = New-Object Windows.Forms.TextBox; $filtro.SetBounds(96, 12, 220, 28)
$filtra = New-Object Windows.Forms.Button; $filtra.Text = 'Filtra'; $filtra.SetBounds(326, 10, 90, 32)
$alto.Controls.AddRange(@($e1, $filtro, $filtra))
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$rinnova = New-Object Windows.Forms.Button; $rinnova.Text = 'Rinnova abbonamento...'; $rinnova.SetBounds(12, 10, 210, 36)
$sospendi = New-Object Windows.Forms.Button; $sospendi.Text = 'Sospendi'; $sospendi.SetBounds(232, 10, 120, 36)
$basso.Controls.AddRange(@($rinnova, $sospendi))
function Riempi($t) {
    $elenco.Items.Clear()
    foreach ($r in $iscritti) { if (-not $t -or $r[1] -like "*$t*") { [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) } }
}
$filtra.Add_Click({ Riempi $filtro.Text.Trim() })
$filtro.Add_KeyDown({ if ($_.KeyCode -eq 'Return') { $_.SuppressKeyPress = $true; Riempi $filtro.Text.Trim() } })
$sospendi.Add_Click({ if ($elenco.SelectedItems.Count) { Segna 'sospeso' @{ v = $elenco.SelectedItems[0].Text } } })
$rinnova.Add_Click({
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un iscritto.', 'FitLago', 'OK', 'Warning'); return }
    $riga = $elenco.SelectedItems[0]
    $d = New-Object Windows.Forms.Form
    $d.Text = 'Rinnovo abbonamento'; $d.ClientSize = New-Object Drawing.Size 430, 300; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($riga.SubItems[1].Text) (tessera $($riga.Text))"; $chi.SetBounds(20, 18, 390, 24)
    $ld = New-Object Windows.Forms.Label; $ld.Text = 'Durata'; $ld.SetBounds(20, 58, 100, 24)
    $durata = New-Object Windows.Forms.ComboBox; $durata.DropDownStyle = 'DropDownList'; $durata.SetBounds(130, 55, 180, 28)
    '1 mese', '3 mesi', '6 mesi', '12 mesi' | ForEach-Object { [void]$durata.Items.Add($_) }; $durata.SelectedIndex = 0
    $g = New-Object Windows.Forms.GroupBox; $g.Text = 'Pagamento'; $g.SetBounds(20, 96, 390, 66)
    $x = 16; $modi = @()
    foreach ($m in 'Carta', 'Contanti', 'Bonifico') { $r = New-Object Windows.Forms.RadioButton; $r.Text = $m; $r.SetBounds($x, 26, 115, 28); $g.Controls.Add($r); $modi += $r; $x += 122 }
    $modi[0].Checked = $true
    $ric = New-Object Windows.Forms.CheckBox; $ric.Text = 'Stampa la ricevuta'; $ric.SetBounds(20, 176, 250, 28)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Conferma rinnovo'; $ok.SetBounds(130, 236, 160, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(300, 236, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $come = ($modi | Where-Object { $_.Checked }).Text
        Segna 'rinnovo' @{ tessera = $riga.Text; nome = $riga.SubItems[1].Text; durata = "$($durata.SelectedItem)"; pagamento = $come; ricevuta = $ric.Checked }
        [void][Windows.Forms.MessageBox]::Show($d, "Abbonamento rinnovato: $($durata.SelectedItem), $come.", 'FitLago', 'OK', 'Information'); $d.Close()
    })
    $d.Controls.AddRange(@($chi, $ld, $durata, $g, $ric, $ok, $no))
    [void]$d.ShowDialog($f)
})
$p1.Controls.Add($elenco); $p1.Controls.Add($alto); $p1.Controls.Add($basso)
$tab = Elenco @('Corso', 'Giorno', 'Ora', 'Istruttore', 'Sala') @(150, 140, 100, 220, 120)
foreach ($r in $corsi) { [void]$tab.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
$p2.Controls.Add($tab)
$c = New-Object Windows.Forms.Label; $c.Text = 'Incasso di oggi: 214,00 euro'; $c.SetBounds(20, 20, 400, 28); $p3.Controls.Add($c)
$f.Controls.Add($schede)
Riempi ''
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
