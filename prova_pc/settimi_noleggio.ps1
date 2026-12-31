# Un noleggio di biciclette: l'elenco delle bici, i menu, le finestrelle che chiedono e quelle che vogliono una conferma. Solo ASCII.
# Scrive in un file quello che succede DAVVERO: a giudicare e' lui, non chi lo usa.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$ee = [char]0xE8; $oo = [char]0xF2
# numero;modello;colore;stato
$elenco = @'
1;City uomo;grigia;Libera
2;City uomo;blu;Libera
3;City donna;verde;Fuori
4;City donna;bianca;Libera
5;City donna;blu;In riparazione
6;Elettrica;nera;Libera
7;Elettrica;rossa;Fuori
8;Elettrica;bianca;Libera
9;Mountain bike;arancio;Fuori
10;Mountain bike;nera;Libera
11;Mountain bike;verde;Libera
12;City donna;rossa;Libera
13;Bambino 20;gialla;Libera
14;Bambino 20;azzurra;Libera
15;Bambino 24;rossa;Libera
16;Tandem;crema;Libera
17;Elettrica;blu;Fuori
18;City uomo;nera;Libera
19;Cargo;verde;Libera
20;Tandem;rossa;Fuori
21;City uomo;rossa;Libera
22;Elettrica;grigia;Libera
'@
# bici;cliente;uscita;da riportare entro;riportata
$giornata = @'
7;Ada Conti;09:10;11:00;11:05
14;Fabio Longo;09:30;12:30;12:10
3;Olga Marini;10:00;18:00;
2;Dario Pace;10:40;13:00;12:55
17;Rita Bassi;13:45;17:00;
7;Ivo Leone;14:10;18:30;
9;Lucia Riva;14:30;19:00;
20;Bruno Testa;15:00;19:30;
'@
$bici = @()
foreach ($r in ($elenco -split "`r?`n")) {
    if (-not $r.Trim()) { continue }
    $x = $r.Trim().Split(';'); $bici += [pscustomobject]@{ numero = [int]$x[0]; modello = $x[1]; colore = $x[2]; stato = $x[3] }
}
$script:noleggi = @()
foreach ($r in ($giornata -split "`r?`n")) {
    if (-not $r.Trim()) { continue }
    $x = $r.Trim().Split(';'); $script:noleggi += [pscustomobject]@{ numero = [int]$x[0]; cliente = $x[1]; uscita = $x[2]; entro = $x[3]; rientro = $x[4] }
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Ruote di Lago - Noleggio biciclette'; $f.Size = New-Object Drawing.Size 900, 620; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
function Avvisa($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Ruote di Lago', 'OK', 'Warning') }
function Sicuro($testo) { return ([Windows.Forms.MessageBox]::Show($f, $testo, 'Ruote di Lago', 'YesNo', 'Question', 'Button2') -eq 'Yes') }

$menu = New-Object Windows.Forms.MenuStrip
$mFile = New-Object Windows.Forms.ToolStripMenuItem 'File'
$mNol = New-Object Windows.Forms.ToolStripMenuItem 'Noleggi'
$mBici = New-Object Windows.Forms.ToolStripMenuItem 'Biciclette'
$mAiuto = New-Object Windows.Forms.ToolStripMenuItem 'Aiuto'
$vEsci = New-Object Windows.Forms.ToolStripMenuItem 'Esci'
$vOggi = New-Object Windows.Forms.ToolStripMenuItem 'Noleggi di oggi...'
$vNuovo = New-Object Windows.Forms.ToolStripMenuItem 'Nuovo noleggio...'
$vRientro = New-Object Windows.Forms.ToolStripMenuItem 'Registra un rientro...'
$vRipara = New-Object Windows.Forms.ToolStripMenuItem 'Manda in riparazione...'
$vPronta = New-Object Windows.Forms.ToolStripMenuItem 'Rimetti in servizio...'
$vTogli = New-Object Windows.Forms.ToolStripMenuItem "Togli dall'elenco..."
$vInfo = New-Object Windows.Forms.ToolStripMenuItem 'Informazioni'
[void]$mFile.DropDownItems.Add($vEsci)
[void]$mNol.DropDownItems.Add($vOggi); [void]$mNol.DropDownItems.Add($vNuovo); [void]$mNol.DropDownItems.Add($vRientro)
[void]$mBici.DropDownItems.Add($vRipara); [void]$mBici.DropDownItems.Add($vPronta); [void]$mBici.DropDownItems.Add($vTogli)
[void]$mAiuto.DropDownItems.Add($vInfo)
[void]$menu.Items.AddRange(@($mFile, $mNol, $mBici, $mAiuto)); $f.MainMenuStrip = $menu

$tab = New-Object Windows.Forms.DataGridView
$tab.Dock = 'Fill'; $tab.ReadOnly = $true; $tab.AllowUserToAddRows = $false; $tab.AllowUserToDeleteRows = $false; $tab.RowHeadersVisible = $false; $tab.SelectionMode = 'FullRowSelect'
$tab.AutoSizeColumnsMode = 'Fill'; $tab.BackgroundColor = 'White'
foreach ($c in 'Numero', 'Modello', 'Colore', 'Stato') { [void]$tab.Columns.Add($c, $c) }
$barra = New-Object Windows.Forms.StatusStrip
$conto = New-Object Windows.Forms.ToolStripStatusLabel; [void]$barra.Items.Add($conto)
function Riempi {
    $tab.Rows.Clear()
    foreach ($b in $bici) { if ($b.stato -ne 'Tolta') { [void]$tab.Rows.Add(@("$($b.numero)", $b.modello, $b.colore, $b.stato)) } }
    $conto.Text = "$(@($bici | Where-Object { $_.stato -eq 'Libera' }).Count) libere, $(@($bici | Where-Object { $_.stato -eq 'Fuori' }).Count) fuori, $(@($bici | Where-Object { $_.stato -eq 'In riparazione' }).Count) in riparazione"
}

# La finestrella che chiede una bici e qualcos'altro. Restituisce le risposte, oppure niente se si annulla.
# Ogni casella e' "nome|scelta|scelta...": con le scelte e' una tendina, senza si scrive.
function Chiedi($titolo, $quali, $caselle, $tasto) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $titolo; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.ShowInTaskbar = $false; $d.Font = $f.Font
    $l = New-Object Windows.Forms.Label; $l.Text = 'Bicicletta'; $l.SetBounds(20, 23, 130, 24); $d.Controls.Add($l)
    $quale = New-Object Windows.Forms.ComboBox; $quale.DropDownStyle = 'DropDownList'; $quale.SetBounds(160, 20, 290, 28); $d.Controls.Add($quale)
    foreach ($b in $quali) { [void]$quale.Items.Add("$($b.numero) - $($b.modello), $($b.colore)") }
    $y = 60; $campi = @{}
    foreach ($q in $caselle) {
        $pezzi = $q.Split('|')
        $l = New-Object Windows.Forms.Label; $l.Text = $pezzi[0]; $l.SetBounds(20, ($y + 3), 130, 24); $d.Controls.Add($l)
        if ($pezzi.Count -gt 1) {
            $k = New-Object Windows.Forms.ComboBox; $k.DropDownStyle = 'DropDownList'
            for ($n = 1; $n -lt $pezzi.Count; $n++) { [void]$k.Items.Add($pezzi[$n]) }
        } else { $k = New-Object Windows.Forms.TextBox }
        $k.SetBounds(160, $y, 290, 28); $d.Controls.Add($k); $campi[$pezzi[0]] = $k; $y += 40
    }
    $ok = New-Object Windows.Forms.Button; $ok.Text = $tasto; $ok.SetBounds(160, ($y + 14), 170, 36)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(340, ($y + 14), 110, 36); $no.DialogResult = 'Cancel'
    $ok.Add_Click({
        if ($quale.SelectedIndex -lt 0) { Avvisa 'Scegli prima la bicicletta.'; return }
        foreach ($q in $caselle) {
            $come = $q.Split('|')[0]
            if ($come -ne 'Nota' -and -not $campi[$come].Text.Trim()) { Avvisa "Manca una cosa: $come."; return }
        }
        $d.DialogResult = 'OK'
    })
    $d.Controls.AddRange(@($ok, $no)); $d.CancelButton = $no
    $d.ClientSize = New-Object Drawing.Size 472, ($y + 66)
    if ($d.ShowDialog($f) -ne 'OK') { return $null }
    $fuori = @{ numero = [int]("$($quale.SelectedItem)".Split(' ')[0]) }
    foreach ($q in $caselle) { $come = $q.Split('|')[0]; $fuori[$come] = $campi[$come].Text.Trim() }
    return $fuori
}
function Quella($numero) { return ($bici | Where-Object { $_.numero -eq $numero }) }

$vOggi.Add_Click({
    $d = New-Object Windows.Forms.Form
    $d.Text = 'Noleggi di oggi'; $d.ClientSize = New-Object Drawing.Size 720, 360; $d.StartPosition = 'CenterParent'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.ShowInTaskbar = $false; $d.Font = $f.Font
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.Dock = 'Fill'
    [void]$l.Columns.Add('Bici', 70); [void]$l.Columns.Add('Cliente', 230); [void]$l.Columns.Add('Uscita', 110); [void]$l.Columns.Add('Da riportare entro', 150); [void]$l.Columns.Add('Riportata', 120)
    foreach ($q in $script:noleggi) { [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@("$($q.numero)", $q.cliente, $q.uscita, $q.entro, $q.rientro)))) }
    $d.Controls.Add($l)
    [void]$d.ShowDialog($f)
})
$vNuovo.Add_Click({
    $s = Chiedi 'Nuovo noleggio' @($bici | Where-Object { $_.stato -eq 'Libera' }) @('Cliente', 'Da riportare entro') 'Noleggia'
    if (-not $s) { return }
    $b = Quella $s.numero; $b.stato = 'Fuori'
    $script:noleggi += [pscustomobject]@{ numero = $b.numero; cliente = $s['Cliente']; uscita = (Get-Date).ToString('HH:mm'); entro = $s['Da riportare entro']; rientro = '' }
    Segna 'noleggio' @{ bici = $b.numero; cliente = $s['Cliente']; entro = $s['Da riportare entro'] }
    Riempi
})
$vRientro.Add_Click({
    $s = Chiedi 'Registra un rientro' @($bici | Where-Object { $_.stato -eq 'Fuori' }) @() 'Registra'
    if (-not $s) { return }
    $b = Quella $s.numero
    if (-not (Sicuro "La bici $($b.numero) $ee tornata? Il noleggio si chiude adesso.")) { return }
    $b.stato = 'Libera'
    foreach ($q in $script:noleggi) { if ($q.numero -eq $b.numero -and -not $q.rientro) { $q.rientro = (Get-Date).ToString('HH:mm') } }
    Segna 'rientro' @{ bici = $b.numero }
    Riempi
})
$vRipara.Add_Click({
    $s = Chiedi 'Manda in riparazione' @($bici | Where-Object { $_.stato -ne 'Tolta' -and $_.stato -ne 'In riparazione' }) @('Guasto|Gomma forata|Freni|Catena|Luci|Sella o manubrio|Altro', 'Nota') 'Avanti'
    if (-not $s) { return }
    $b = Quella $s.numero
    if ($b.stato -eq 'Fuori') { Avvisa "La bici $($b.numero) $ee fuori: prima registra il rientro."; return }
    if (-not (Sicuro "Mandare in riparazione la bici $($b.numero) ($($b.modello), $($b.colore))? Finch$([char]0xE9) non torna in servizio non si pu$oo noleggiare.")) { return }
    $b.stato = 'In riparazione'
    Segna 'riparazione' @{ bici = $b.numero; guasto = $s['Guasto']; nota = $s['Nota'] }
    Riempi
})
$vPronta.Add_Click({
    $s = Chiedi 'Rimetti in servizio' @($bici | Where-Object { $_.stato -eq 'In riparazione' }) @() 'Avanti'
    if (-not $s) { return }
    $b = Quella $s.numero
    if (-not (Sicuro "La bici $($b.numero) $ee a posto e torna libera?")) { return }
    $b.stato = 'Libera'
    Segna 'servizio' @{ bici = $b.numero }
    Riempi
})
$vTogli.Add_Click({
    $s = Chiedi "Togli dall'elenco" @($bici | Where-Object { $_.stato -ne 'Tolta' -and $_.stato -ne 'Fuori' }) @() 'Avanti'
    if (-not $s) { return }
    $b = Quella $s.numero
    if (-not (Sicuro "Togliere per sempre dall'elenco la bici $($b.numero) ($($b.modello), $($b.colore))?")) { return }
    $b.stato = 'Tolta'
    Segna 'tolta' @{ bici = $b.numero }
    Riempi
})
$vEsci.Add_Click({ $f.Close() })
$vInfo.Add_Click({ [void][Windows.Forms.MessageBox]::Show($f, 'Ruote di Lago 2.3', 'Informazioni') })

$f.Controls.Add($tab); $f.Controls.Add($menu); $f.Controls.Add($barra)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
