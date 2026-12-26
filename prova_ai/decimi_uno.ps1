# Il banco di una lavanderia: i capi che sono in negozio, il listino, e una finestra a parte per ogni capo nuovo. Jack non l'ha mai visto. Solo ASCII.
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
$inv = [Globalization.CultureInfo]::InvariantCulture
$urgente = 'S' + [char]0xEC
$capi = @(
    @('Bice Landi', 'Coperta', '1', 'Ad acqua', '05/01/2027', 'No'), @('Elio Corso', 'Pantaloni', '2', 'A secco', '07/01/2027', 'No'), @('Mirco Sella', 'Abito', '1', 'A secco', '09/01/2027', 'No'))
$listino = @(
    @('Abito', '9,00', '12,00', '5,00'), @('Camicia', '3,50', '5,00', '2,50'), @('Cappotto', '12,00', '15,00', '7,00'), @('Coperta', '11,00', '14,00', '6,00'), @('Giacca', '7,00', '9,00', '4,50'),
    @('Gonna', '5,00', '7,00', '3,50'), @('Pantaloni', '4,50', '6,50', '3,00'), @('Piumone', '16,00', '20,00', '-'), @('Tenda', '8,00', '11,00', '5,00'), @('Tovaglia', '6,00', '8,00', '3,50'))
$trattamenti = 'Ad acqua', 'A secco', 'Solo stiro'
$f = New-Object Windows.Forms.Form
$f.Text = 'Lavanderia Verdolini - Banco'; $f.Size = New-Object Drawing.Size 980, 600; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$pagine = New-Object Windows.Forms.TabControl; $pagine.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Capi in negozio'; $p2 = New-Object Windows.Forms.TabPage 'Listino'
[void]$pagine.TabPages.AddRange(@($p1, $p2))
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = 'Pronto'; [void]$barra.Items.Add($detto)
function Elenco($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
function Etichetta($dove, $testo, $x, $y, $largo) { $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds($x, $y, $largo, 24); $dove.Controls.Add($e) }
$tCapi = Elenco @('Cliente', 'Capo', 'Quanti', 'Trattamento', 'Pronto per il', 'Urgente') @(250, 170, 90, 170, 150, 100)
$tPrezzi = Elenco @('Capo', 'Ad acqua', 'A secco', 'Solo stiro') @(240, 150, 150, 150)
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 54
$nuovo = New-Object Windows.Forms.Button; $nuovo.Text = 'Capo nuovo...'; $nuovo.SetBounds(8, 9, 170, 36)
$togli = New-Object Windows.Forms.Button; $togli.Text = 'Togli il capo selezionato'; $togli.SetBounds(188, 9, 230, 36)
$basso.Controls.AddRange(@($nuovo, $togli))
$script:ultimo = 0
function Metti($valori) {
    $script:ultimo = $script:ultimo + 1
    $riga = New-Object Windows.Forms.ListViewItem (, [string[]]$valori); $riga.Tag = "$($script:ultimo)"
    [void]$tCapi.Items.Add($riga)
    return "$($script:ultimo)"
}
$nuovo.Add_Click({
    $d = New-Object Windows.Forms.Form
    $d.Text = 'Capo nuovo'; $d.ClientSize = New-Object Drawing.Size 470, 356; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    Etichetta $d 'Cliente' 20 23 120
    $tCli = New-Object Windows.Forms.TextBox; $tCli.SetBounds(150, 20, 300, 28); $d.Controls.Add($tCli)
    Etichetta $d 'Capo' 20 63 120
    $cCap = New-Object Windows.Forms.ComboBox; $cCap.DropDownStyle = 'DropDownList'; $cCap.MaxDropDownItems = 12; $cCap.SetBounds(150, 60, 200, 28); $d.Controls.Add($cCap)
    foreach ($p in $listino) { [void]$cCap.Items.Add($p[0]) }
    Etichetta $d 'Quanti' 20 103 120
    $nQua = New-Object Windows.Forms.NumericUpDown; $nQua.Minimum = 1; $nQua.Maximum = 60; $nQua.SetBounds(150, 100, 80, 28); $d.Controls.Add($nQua)
    $g = New-Object Windows.Forms.GroupBox; $g.Text = 'Trattamento'; $g.SetBounds(20, 138, 430, 64); $d.Controls.Add($g)
    $modi = @(); $x = 16
    foreach ($t in $trattamenti) { $b = New-Object Windows.Forms.RadioButton; $b.Text = $t; $b.SetBounds($x, 26, 125, 28); $g.Controls.Add($b); $modi += $b; $x += 135 }
    $modi[0].Checked = $true
    Etichetta $d 'Pronto per il' 20 219 120
    $tPro = New-Object Windows.Forms.TextBox; $tPro.SetBounds(150, 216, 120, 28); $d.Controls.Add($tPro)
    Etichetta $d '(gg/mm/aaaa)' 280 219 150
    $cUrg = New-Object Windows.Forms.CheckBox; $cUrg.Text = 'Urgente'; $cUrg.SetBounds(150, 254, 200, 28); $d.Controls.Add($cUrg)
    $ancora = New-Object Windows.Forms.Button; $ancora.Text = 'Salva e nuovo'; $ancora.SetBounds(20, 300, 140, 38); $d.Controls.Add($ancora)
    $basta = New-Object Windows.Forms.Button; $basta.Text = 'Salva e chiudi'; $basta.SetBounds(170, 300, 140, 38); $d.Controls.Add($basta)
    $niente = New-Object Windows.Forms.Button; $niente.Text = 'Annulla'; $niente.SetBounds(320, 300, 130, 38); $d.Controls.Add($niente)
    $salva = {   # mette il capo nell'elenco e dice se c'e' riuscito
        $chi = $tCli.Text.Trim()
        if (-not $chi -or $cCap.SelectedIndex -lt 0) { [void][Windows.Forms.MessageBox]::Show($d, 'Scrivi il cliente e scegli il capo.', 'Lavanderia', 'OK', 'Warning'); return $false }
        try { $quando = [DateTime]::ParseExact($tPro.Text.Trim(), 'd/M/yyyy', $inv) }
        catch { [void][Windows.Forms.MessageBox]::Show($d, "La data va scritta cos$([char]0xEC): gg/mm/aaaa.", 'Lavanderia', 'OK', 'Warning'); return $false }
        $giorno = $quando.ToString('dd/MM/yyyy', $inv); $capo = "$($cCap.SelectedItem)"; $quanti = [int]$nQua.Value
        $come = "$(($modi | Where-Object { $_.Checked }).Text)"; $fretta = $(if ($cUrg.Checked) { $urgente } else { 'No' })
        $numero = Metti @($chi, $capo, "$quanti", $come, $giorno, $fretta)
        Segna 'capo' @{ n = $numero; cliente = $chi; capo = $capo; quanti = $quanti; trattamento = $come; pronto = $giorno; urgente = $cUrg.Checked }
        $detto.Text = "Capo preso: $chi, $quanti x $capo, pronto per il $giorno"
        return $true
    }
    $ancora.Add_Click({
        if (& $salva) {   # la finestra resta aperta e vuota; il cliente resta scritto, perche' spesso ne porta piu' d'uno
            $cCap.SelectedIndex = -1; $nQua.Value = 1; $modi[0].Checked = $true; $tPro.Text = ''; $cUrg.Checked = $false
            [void]$tCli.Focus(); $tCli.SelectAll()
        }
    })
    $basta.Add_Click({ if (& $salva) { $d.Close() } })
    $niente.Add_Click({ $d.Close() })
    [void]$d.ShowDialog($f)
})
$togli.Add_Click({
    if (-not $tCapi.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, "Seleziona prima un capo nell'elenco.", 'Lavanderia', 'OK', 'Information'); return }
    $riga = $tCapi.SelectedItems[0]
    $chiedo = "Togliere dall'elenco: $($riga.SubItems[2].Text) x $($riga.SubItems[1].Text), $($riga.Text)?"
    if ([Windows.Forms.MessageBox]::Show($f, $chiedo, 'Togli capo', 'YesNo', 'Question') -eq 'Yes') {
        Segna 'tolto' @{ n = "$($riga.Tag)" }
        $riga.Remove()
        $detto.Text = 'Capo tolto'
    }
})
foreach ($p in $listino) { [void]$tPrezzi.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$p))) }
foreach ($c in $capi) {
    $numero = Metti $c
    Segna 'era' @{ n = $numero; cliente = $c[0]; capo = $c[1]; quanti = [int]$c[2]; trattamento = $c[3]; pronto = $c[4]; urgente = ($c[5] -ne 'No') }
}
$p1.Controls.Add($tCapi); $p1.Controls.Add($basso)
$p2.Controls.Add($tPrezzi)
$f.Controls.Add($pagine); $f.Controls.Add($barra)
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
