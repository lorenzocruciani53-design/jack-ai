# L'agenda di uno studio di fisioterapia: tre linguette, e una scheda che ne ha due. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$script:sedute = @(
    @('101', 'gio 14/01/2027', '09:00', 'Ugo Conti', 'Marta Fonti', '', ''),
    @('102', 'gio 14/01/2027', '09:45', 'Elda Prati', 'Marta Fonti', '', ''),
    @('103', 'gio 14/01/2027', '11:15', 'Renzo Prati', 'Dario Longo', '', ''),
    @('104', 'ven 15/01/2027', '09:00', 'Sara Leone', 'Marta Fonti', 'Paziente', 'turno di lavoro'),
    @('105', 'ven 15/01/2027', '09:45', 'Bruno Villa', 'Dario Longo', '', ''),
    @('106', 'mar 19/01/2027', '10:30', 'Ivo Greco', 'Dario Longo', 'Studio', 'corso'),
    @('107', 'gio 21/01/2027', '09:45', 'Elda Prati', 'Marta Fonti', '', ''))
$giorni = 'lun 11/01/2027', 'mar 12/01/2027', 'mer 13/01/2027', 'gio 14/01/2027', 'ven 15/01/2027', 'lun 18/01/2027', 'mar 19/01/2027', 'mer 20/01/2027', 'gio 21/01/2027', 'ven 22/01/2027'
$ore = '08:15', '09:00', '09:45', '10:30', '11:15', '12:00', '15:00', '15:45', '16:30', '17:15'
$f = New-Object Windows.Forms.Form
$f.Text = 'Studio Verdolini - Fisioterapia'; $f.Size = New-Object Drawing.Size 980, 580; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
function Lista($nomi, $larghe) {
    $v = New-Object Windows.Forms.ListView; $v.View = 'Details'; $v.FullRowSelect = $true; $v.GridLines = $true; $v.MultiSelect = $false; $v.HideSelection = $false; $v.Dock = 'Fill'
    for ($n = 0; $n -lt $nomi.Count; $n++) { [void]$v.Columns.Add($nomi[$n], $larghe[$n]) }
    return $v
}
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$pagSedute = New-Object Windows.Forms.TabPage; $pagSedute.Text = 'Sedute'
$pagPazienti = New-Object Windows.Forms.TabPage; $pagPazienti.Text = 'Pazienti'
$pagStudio = New-Object Windows.Forms.TabPage; $pagStudio.Text = 'Terapisti'
$l = Lista @('N.', 'Giorno', 'Ora', 'Paziente', 'Terapista', 'Spostata su richiesta di') @(60, 150, 80, 200, 180, 210)
$p = Lista @('Paziente', 'Telefono', 'Sedute fatte') @(240, 180, 140)
$righe = @(@('Ugo Conti', '333 5550211', '4'), @('Ivo Greco', '333 5550212', '9'), @('Sara Leone', '333 5550213', '2'), @('Elda Prati', '333 5550214', '6'), @('Renzo Prati', '333 5550215', '1'), @('Bruno Villa', '333 5550216', '3'))
foreach ($r in $righe) { [void]$p.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
$t = Lista @('Terapista', 'Giorni') @(240, 320)
foreach ($r in @(@('Marta Fonti', 'dal lunedi al venerdi'), @('Dario Longo', 'martedi, giovedi e venerdi'))) { [void]$t.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
function Riempi {
    $l.Items.Clear()
    foreach ($s in $script:sedute) { [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($s[0], $s[1], $s[2], $s[3], $s[4], $s[5])))) }
}
function Etichetta($testo, $y) {
    $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds(20, ($y + 4), 130, 24)
    return $e
}
function Tendina($voci, $scelta, $y) {
    $c = New-Object Windows.Forms.ComboBox; $c.DropDownStyle = 'DropDownList'; $c.SetBounds(160, $y, 230, 28)
    foreach ($x in $voci) { [void]$c.Items.Add($x) }
    $c.SelectedItem = $scelta
    return $c
}
function Scheda {
    if (-not $l.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima una seduta.', 'Studio Verdolini', 'OK', 'Warning'); return }
    $numero = $l.SelectedItems[0].Text
    $s = $script:sedute | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Seduta $numero - $($s[3])"; $d.ClientSize = New-Object Drawing.Size 460, 320; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $dentro = New-Object Windows.Forms.TabControl; $dentro.SetBounds(12, 12, 436, 230)
    $pagUno = New-Object Windows.Forms.TabPage; $pagUno.Text = 'Appuntamento'
    $pagDue = New-Object Windows.Forms.TabPage; $pagDue.Text = 'Spostamento'
    $giorno = Tendina $giorni $s[1] 20
    $ora = Tendina $ore $s[2] 66
    $chi = Tendina @('Marta Fonti', 'Dario Longo') $s[4] 112
    $pagUno.Controls.Add((Etichetta 'Giorno' 20)); $pagUno.Controls.Add($giorno)
    $pagUno.Controls.Add((Etichetta 'Ora' 66)); $pagUno.Controls.Add($ora)
    $pagUno.Controls.Add((Etichetta 'Terapista' 112)); $pagUno.Controls.Add($chi)
    $chiesto = Tendina @('', 'Paziente', 'Familiare', 'Medico', 'Studio') $s[5] 20
    $motivo = New-Object Windows.Forms.TextBox; $motivo.Text = $s[6]; $motivo.SetBounds(160, 66, 230, 28)
    $pagDue.Controls.Add((Etichetta 'Chiesto da' 20)); $pagDue.Controls.Add($chiesto)
    $pagDue.Controls.Add((Etichetta 'Motivo' 66)); $pagDue.Controls.Add($motivo)
    $dentro.TabPages.Add($pagUno); $dentro.TabPages.Add($pagDue)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(210, 262, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(334, 262, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $s[1] = "$($giorno.SelectedItem)"; $s[2] = "$($ora.SelectedItem)"; $s[4] = "$($chi.SelectedItem)"; $s[5] = "$($chiesto.SelectedItem)"; $s[6] = $motivo.Text.Trim()
        Segna 'salvato' @{ numero = $s[0]; giorno = $s[1]; ora = $s[2]; paziente = $s[3]; terapista = $s[4]; chiesto = $s[5]; motivo = $s[6] }
        $d.Close()
    })
    $d.Controls.AddRange(@($dentro, $ok, $no))
    [void]$d.ShowDialog($f)
    Riempi
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri seduta'; $apri.SetBounds(12, 10, 160, 36); $apri.Add_Click({ Scheda })
$basso.Controls.Add($apri)
$l.Add_DoubleClick({ Scheda })
$pagSedute.Controls.Add($l); $pagSedute.Controls.Add($basso)
$pagPazienti.Controls.Add($p)
$pagStudio.Controls.Add($t)
$schede.TabPages.Add($pagSedute); $schede.TabPages.Add($pagPazienti); $schede.TabPages.Add($pagStudio)
$f.Controls.Add($schede)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
