# Le prenotazioni di un teatro: a sinistra l'elenco, a destra la scheda, che si cambia solo dopo Modifica e resta com'era senza Salva. Jack non l'ha mai vista. Solo ASCII.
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
$prese = @(
    @{ n = '097'; nome = 'Arturo Belli'; telefono = '333 5550151'; spettacolo = 'La locandiera'; posti = 'C7'; prezzo = '18,00'; biglietti = 'Consegnati'; giorno = '16/01/2027'; ridotto = $false },
    @{ n = '101'; nome = 'Elsa Monti'; telefono = '333 5550128'; spettacolo = 'Il ventaglio'; posti = 'B3, B4'; prezzo = '36,00'; biglietti = 'Consegnati'; giorno = '09/01/2027'; ridotto = $false },
    @{ n = '104'; nome = 'Elsa Montini'; telefono = '333 5550157'; spettacolo = 'La locandiera'; posti = 'F10'; prezzo = '18,00'; biglietti = 'Per posta'; giorno = '16/01/2027'; ridotto = $false },
    @{ n = '107'; nome = 'Tito Rossini'; telefono = '333 5550160'; spettacolo = 'Il ventaglio'; posti = 'D1, D2'; prezzo = '24,00'; biglietti = 'Per email'; giorno = '09/01/2027'; ridotto = $true },
    @{ n = '110'; nome = 'Elsa Monti'; telefono = '333 5550182'; spettacolo = 'La locandiera'; posti = 'E5, E6'; prezzo = '36,00'; biglietti = 'Per posta'; giorno = '16/01/2027'; ridotto = $false },
    @{ n = '111'; nome = 'Norma Gatti'; telefono = '333 5550163'; spettacolo = 'La finta malata'; posti = 'G2'; prezzo = '18,00'; biglietti = 'Alla cassa'; giorno = '30/01/2027'; ridotto = $false },
    @{ n = '113'; nome = 'Remo Monti'; telefono = '333 5550166'; spettacolo = 'La locandiera'; posti = 'E8'; prezzo = '12,00'; biglietti = 'Per posta'; giorno = '16/01/2027'; ridotto = $true },
    @{ n = '114'; nome = 'Ida Ferrante'; telefono = '333 5550169'; spettacolo = 'Il ventaglio'; posti = 'H4, H5, H6'; prezzo = '36,00'; biglietti = 'Per email'; giorno = '09/01/2027'; ridotto = $true })
$inv = [Globalization.CultureInfo]::InvariantCulture
$f = New-Object Windows.Forms.Form
$f.Text = 'Teatro Verdolini - Prenotazioni'; $f.Size = New-Object Drawing.Size 980, 600; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false
$elenco.Dock = 'Left'; $elenco.Width = 520
[void]$elenco.Columns.Add('N.', 50); [void]$elenco.Columns.Add('Nome', 150); [void]$elenco.Columns.Add('Spettacolo', 170); [void]$elenco.Columns.Add('Posti', 125)
$scheda = New-Object Windows.Forms.Panel; $scheda.Dock = 'Fill'
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = 'Scegli una prenotazione'; [void]$barra.Items.Add($detto)
function Avviso($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Teatro', 'OK', 'Warning') }
function Etichetta($testo, $y) { $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds(16, ($y + 3), 110, 24); $scheda.Controls.Add($e) }
function Casella($testo, $y) {
    Etichetta $testo $y
    $t = New-Object Windows.Forms.TextBox; $t.SetBounds(130, $y, 280, 28); $scheda.Controls.Add($t)
    return $t
}
$titolo = New-Object Windows.Forms.Label; $titolo.Text = 'Prenotazione'; $titolo.Font = New-Object Drawing.Font 'Segoe UI', 13; $titolo.SetBounds(16, 12, 390, 30); $scheda.Controls.Add($titolo)
$tNom = Casella 'Nome' 54
$tTel = Casella 'Telefono' 94
$tSpe = Casella 'Spettacolo' 134
$tPos = Casella 'Posti' 174
$tPre = Casella 'Prezzo' 214
Etichetta 'Biglietti' 254
$cBig = New-Object Windows.Forms.ComboBox; $cBig.DropDownStyle = 'DropDownList'; $cBig.SetBounds(130, 254, 200, 28); $scheda.Controls.Add($cBig)
foreach ($x in 'Alla cassa', 'Per posta', 'Per email', 'Consegnati') { [void]$cBig.Items.Add($x) }
Etichetta 'Giorno' 294
$dGio = New-Object Windows.Forms.DateTimePicker; $dGio.Format = 'Custom'; $dGio.CustomFormat = 'dd/MM/yyyy'; $dGio.SetBounds(130, 294, 150, 28); $scheda.Controls.Add($dGio)
$cRid = New-Object Windows.Forms.CheckBox; $cRid.Text = 'Ridotto'; $cRid.SetBounds(130, 334, 200, 28); $scheda.Controls.Add($cRid)
$modifica = New-Object Windows.Forms.Button; $modifica.Text = 'Modifica'; $modifica.SetBounds(16, 384, 120, 36); $scheda.Controls.Add($modifica)
$salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva'; $salva.SetBounds(146, 384, 120, 36); $scheda.Controls.Add($salva)
$annulla = New-Object Windows.Forms.Button; $annulla.Text = 'Annulla'; $annulla.SetBounds(276, 384, 120, 36); $scheda.Controls.Add($annulla)
$script:aperta = $null; $script:riga = $null
function Sblocca($si) {
    foreach ($c in $tNom, $tTel, $tSpe, $tPos, $tPre, $cBig, $dGio, $cRid) { $c.Enabled = $si }
    $salva.Enabled = $si; $annulla.Enabled = $si; $modifica.Enabled = -not $si; $elenco.Enabled = -not $si
}
function Mostra {
    $s = $script:aperta
    if (-not $s) { return }
    $titolo.Text = "Prenotazione n. $($s.n)"
    $tNom.Text = $s.nome; $tTel.Text = $s.telefono; $tSpe.Text = $s.spettacolo; $tPos.Text = $s.posti; $tPre.Text = $s.prezzo
    $cBig.SelectedItem = $s.biglietti
    $dGio.Value = [DateTime]::ParseExact($s.giorno, 'dd/MM/yyyy', $inv)
    $cRid.Checked = $s.ridotto
}
$elenco.Add_SelectedIndexChanged({
    if (-not $elenco.SelectedItems.Count) { return }
    $script:riga = $elenco.SelectedItems[0]
    foreach ($s in $prese) { if ($s.n -eq $script:riga.Text) { $script:aperta = $s } }
    Mostra
    $detto.Text = "Prenotazione n. $($script:riga.Text)"
})
$modifica.Add_Click({
    if (-not $script:aperta) { Avviso "Scegli prima una prenotazione nell'elenco."; return }
    Sblocca $true
    [void]$tNom.Focus()
    $detto.Text = "Prenotazione n. $($script:aperta.n): ricordati di salvare"
})
$annulla.Add_Click({ Mostra; Sblocca $false; $detto.Text = 'Modifiche annullate' })
$salva.Add_Click({
    if (-not $tNom.Text.Trim() -or -not $tTel.Text.Trim() -or -not $tSpe.Text.Trim()) { Avviso 'Nome, telefono e spettacolo non possono restare vuoti.'; return }
    $s = $script:aperta
    $s.nome = $tNom.Text.Trim(); $s.telefono = $tTel.Text.Trim(); $s.spettacolo = $tSpe.Text.Trim(); $s.posti = $tPos.Text.Trim(); $s.prezzo = $tPre.Text.Trim()
    $s.biglietti = "$($cBig.SelectedItem)"; $s.giorno = $dGio.Value.ToString('dd/MM/yyyy', $inv); $s.ridotto = $cRid.Checked
    Segna 'scheda' $s
    $script:riga.SubItems[1].Text = $s.nome; $script:riga.SubItems[2].Text = $s.spettacolo; $script:riga.SubItems[3].Text = $s.posti
    Sblocca $false
    $detto.Text = "Prenotazione n. $($s.n) salvata"
})
foreach ($s in $prese) {
    [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($s.n, $s.nome, $s.spettacolo, $s.posti))))
    Segna 'era' $s
}
$f.Controls.Add($scheda); $f.Controls.Add($elenco); $f.Controls.Add($barra)
Sblocca $false
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
