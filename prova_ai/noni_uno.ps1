# La segreteria di un'autoscuola: allievi, guide, esami. Jack non l'ha mai vista. Solo ASCII.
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
$a = [char]0xE0
$allievi = @(
    @('0412', 'Bassi Lorena', '333 5550111', 'B', '14/05/2027'), @('0415', 'Conti Sara', '333 5550114', 'B', '02/06/2027'), @('0416', 'Conti Silvia', '333 5550117', 'B', '19/04/2027'),
    @('0420', 'Fontana Daria', '333 5550121', 'A2', '30/06/2027'), @('0421', 'Fonti Dario', '333 5550123', 'B', '11/03/2027'), @('0427', 'Grassi Ivan', '333 5550126', 'B', '25/02/2027'),
    @('0430', 'Marra Elisa', '333 5550135', 'B', '07/07/2027'), @('0433', 'Testa Mara', '333 5550138', 'B', '21/05/2027'), @('0434', 'Testi Omar', '333 5550141', 'B', '16/04/2027'))
$istruttori = 'Monti Rita', 'Sala Gino', 'Vinci Carlo'
$percorsi = "Citt$a", 'Extraurbana', 'Autostrada', 'Notturna'
$guide = @(
    @('18/01/2027', '09:00', 'Grassi Ivan', 'Sala Gino', 'Extraurbana', 'Manuale'), @('19/01/2027', '16:00', 'Bassi Lorena', 'Monti Rita', "Citt$a", 'Manuale'),
    @('22/01/2027', '10:00', 'Conti Silvia', 'Monti Rita', 'Autostrada', 'Automatico'))
$esami = @(@('Teoria', '12/01/2027', '09:30', 'Testa Mara'), @('Teoria', '12/01/2027', '09:30', 'Fontana Daria'), @('Pratica', '26/01/2027', '11:00', 'Grassi Ivan'))
$f = New-Object Windows.Forms.Form
$f.Text = 'Autoscuola Verdolini - Segreteria'; $f.Size = New-Object Drawing.Size 980, 660; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Allievi'; $p2 = New-Object Windows.Forms.TabPage 'Guide'; $p3 = New-Object Windows.Forms.TabPage 'Esami'
[void]$schede.TabPages.AddRange(@($p1, $p2, $p3))
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = 'Pronto'; [void]$barra.Items.Add($detto)
function Avviso($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Autoscuola', 'OK', 'Warning') }
function Elenco($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
function Etichetta($dove, $testo, $x, $y, $largo) { $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds($x, $y, $largo, 24); $dove.Controls.Add($e) }
function Tendina($dove, $voci, $x, $y, $largo) {
    $c = New-Object Windows.Forms.ComboBox; $c.DropDownStyle = 'DropDownList'; $c.MaxDropDownItems = 14; $c.SetBounds($x, $y, $largo, 28)
    foreach ($v in $voci) { [void]$c.Items.Add("$v") }
    $dove.Controls.Add($c)
    return $c
}
# --- allievi
$tAll = Elenco @('Registro', 'Cognome e nome', 'Telefono', 'Patente', 'Foglio rosa fino al') @(100, 280, 160, 100, 180)
foreach ($r in $allievi) { [void]$tAll.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
$p1.Controls.Add($tAll)
# --- guide: in alto la guida nuova, sotto quelle gia' segnate
$tGui = Elenco @('Giorno', 'Ora', 'Allievo', 'Istruttore', 'Percorso', 'Cambio') @(120, 80, 220, 180, 150, 140)
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 166
$g = New-Object Windows.Forms.GroupBox; $g.Text = 'Nuova guida'; $g.SetBounds(8, 4, 930, 154)
$ore = foreach ($h in 8..19) { foreach ($m in '00', '30') { '{0:00}:{1}' -f $h, $m } }
Etichetta $g 'Allievo' 16 33 74
$cAll = Tendina $g ($allievi | ForEach-Object { $_[1] }) 92 30 230
Etichetta $g 'Istruttore' 350 33 80
$cIst = Tendina $g $istruttori 432 30 200
Etichetta $g 'Giorno' 16 73 74
$cGio = New-Object Windows.Forms.DateTimePicker; $cGio.Format = 'Custom'; $cGio.CustomFormat = 'dd/MM/yyyy'; $cGio.SetBounds(92, 70, 150, 28); $g.Controls.Add($cGio)
Etichetta $g 'Ora' 270 73 40
$cOra = Tendina $g $ore 312 70 90
Etichetta $g 'Percorso' 430 73 74
$cPer = Tendina $g $percorsi 506 70 160
$cAut = New-Object Windows.Forms.CheckBox; $cAut.Text = 'Cambio automatico'; $cAut.SetBounds(700, 70, 200, 28); $g.Controls.Add($cAut)
$aggiungi = New-Object Windows.Forms.Button; $aggiungi.Text = 'Aggiungi guida'; $aggiungi.SetBounds(92, 110, 170, 34); $g.Controls.Add($aggiungi)
$alto.Controls.Add($g)
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 50
$togli = New-Object Windows.Forms.Button; $togli.Text = 'Togli la guida selezionata'; $togli.SetBounds(8, 8, 230, 34); $basso.Controls.Add($togli)
$script:ultima = 0
function Metti($r) {
    $script:ultima = $script:ultima + 1
    $v = New-Object Windows.Forms.ListViewItem (, [string[]]$r); $v.Tag = "$($script:ultima)"
    [void]$tGui.Items.Add($v)
    return "$($script:ultima)"
}
function Svuota { $cAll.SelectedIndex = -1; $cOra.SelectedIndex = -1; $cPer.SelectedIndex = -1; $cAut.Checked = $false }
$aggiungi.Add_Click({
    if ($cAll.SelectedIndex -lt 0 -or $cIst.SelectedIndex -lt 0 -or $cOra.SelectedIndex -lt 0 -or $cPer.SelectedIndex -lt 0) { Avviso 'Scegli allievo, istruttore, ora e percorso.'; return }
    $giorno = $cGio.Value.ToString('dd/MM/yyyy', [Globalization.CultureInfo]::InvariantCulture)
    $ora = "$($cOra.SelectedItem)"; $chi = "$($cAll.SelectedItem)"; $con = "$($cIst.SelectedItem)"; $percorso = "$($cPer.SelectedItem)"
    $cambio = $(if ($cAut.Checked) { 'Automatico' } else { 'Manuale' })
    foreach ($v in $tGui.Items) {
        if ($v.SubItems[0].Text -eq $giorno -and $v.SubItems[1].Text -eq $ora) {
            if ($v.SubItems[2].Text -eq $chi) { Avviso "$chi ha gia' una guida il $giorno alle $ora."; return }
            if ($v.SubItems[3].Text -eq $con) { Avviso "$con e' gia' occupato il $giorno alle $ora."; return }
        }
    }
    $n = Metti @($giorno, $ora, $chi, $con, $percorso, $cambio)
    Segna 'guida' @{ n = $n; giorno = $giorno; ora = $ora; allievo = $chi; istruttore = $con; percorso = $percorso; cambio = $cambio }
    $tGui.EnsureVisible($tGui.Items.Count - 1)
    Svuota
    $detto.Text = "Guida aggiunta: $chi, $giorno alle $ora con $con."
})
$togli.Add_Click({
    if (-not $tGui.SelectedItems.Count) { Avviso "Seleziona prima una guida nell'elenco."; return }
    $v = $tGui.SelectedItems[0]
    $chiedo = "Togliere la guida di $($v.SubItems[2].Text) del $($v.SubItems[0].Text) alle $($v.SubItems[1].Text)?"
    if ([Windows.Forms.MessageBox]::Show($f, $chiedo, 'Togli guida', 'YesNo', 'Question') -eq 'Yes') {
        Segna 'tolta' @{ n = "$($v.Tag)" }
        $v.Remove()
        $detto.Text = 'Guida tolta.'
    }
})
$p2.Controls.Add($tGui); $p2.Controls.Add($alto); $p2.Controls.Add($basso)
# --- esami
$tEsa = Elenco @('Esame', 'Giorno', 'Ora', 'Allievo') @(140, 140, 100, 280)
foreach ($r in $esami) { [void]$tEsa.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
$p3.Controls.Add($tEsa)
foreach ($r in $guide) {
    $n = Metti $r
    Segna 'era' @{ n = $n; giorno = $r[0]; ora = $r[1]; allievo = $r[2]; istruttore = $r[3]; percorso = $r[4]; cambio = $r[5] }
}
$f.Controls.Add($schede); $f.Controls.Add($barra)
Svuota
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
