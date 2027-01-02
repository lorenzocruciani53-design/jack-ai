# Il deposito gomme di un gommista: l'elenco di quelle lasciate dai clienti, la scheda di ognuna, la riconsegna (dal menu, con due domande). Solo ASCII.
# Scrive in un file quello che succede DAVVERO: a giudicare e' lui.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$titolo = 'Deposito pneumatici'; $si = "S$([char]0xEC)"
$script:righe = @(); $script:filtro = ''
foreach ($r in @(
        @('401', 'Belli Orazio', 'Tipo', 'ZA 118 BC', '09/11/2026', '195/65 R15', 'Estive', 'A-03', '5,5 mm', 'No', ''),
        @('402', 'Trasporti Vela', 'Ducato', 'ZB 702 KM', '09/11/2026', '225/75 R16', 'Estive', 'A-07', '4 mm', $si, ''),
        @('403', 'Conti Marisa', 'Ypsilon', 'ZC 455 PD', '10/11/2026', '185/55 R15', 'Estive', 'B-09', '4,5 mm', 'No', ''),
        @('404', 'Moretti Lino', 'Yaris', 'ZC 871 DF', '10/11/2026', '175/65 R15', 'Estive', 'B-02', '6 mm', 'No', ''),
        @('405', 'Danieli Rosa', 'Punto', 'ZA 640 TT', '11/11/2026', '185/65 R15', 'Estive', 'A-11', '3 mm', 'No', ''),
        @('406', 'Fabbrini Carla', 'Polo', 'ZE 209 LS', '12/11/2026', '185/60 R15', 'Estive', 'B-14', '5 mm', $si, ''),
        @('407', 'Orsini Teo', 'Clio', 'ZD 777 NA', '13/11/2026', '195/55 R16', 'Estive', 'C-01', '4 mm', 'No', ''),
        @('408', 'Piras Efisio', 'Berlingo', 'ZB 313 GH', '13/11/2026', '205/60 R16', 'Estive', 'C-04', '3,5 mm', 'No', ''),
        @('409', 'Contini Adele', 'Panda', 'ZF 340 RL', '14/11/2026', '175/65 R14', 'Estive', 'C-11', '6 mm', 'No', ''),
        @('410', 'Salis Marta', 'Aygo', 'ZE 126 VB', '16/11/2026', '165/60 R15', 'Estive', 'C-13', '5,5 mm', 'No', ''),
        @('411', 'Conti Ugo', 'Panda', 'ZF 902 CM', '17/11/2026', '175/65 R14', 'Quattro stagioni', 'C-15', '4 mm', 'No', ''),
        @('412', 'Conti Adele', 'Panda', 'ZD 340 RT', '18/11/2026', '175/65 R14', 'Estive', 'C-17', '2,5 mm', 'No', 'Una riparata a settembre'),
        @('413', 'Panetteria Fiorito', 'Doblo', 'ZA 505 EE', '19/11/2026', '195/65 R16', 'Estive', 'D-01', '3 mm', 'No', ''),
        @('414', 'Zanetti Mara', 'Twingo', 'ZG 044 AK', '19/11/2026', '165/65 R15', 'Estive', 'D-05', '6 mm', 'No', ''),
        @('415', 'Fabbri Ivo', 'Golf', 'ZG 512 KL', '20/11/2026', '205/55 R16', 'Estive', 'D-02', '3,5 mm', $si, ''),
        @('416', 'Greco Tullio', 'Fiesta', 'ZC 618 PP', '20/11/2026', '195/50 R15', 'Estive', 'D-08', '4,5 mm', 'No', ''),
        @('417', 'Vivaio Le Rose', 'Transit', 'ZB 950 WX', '23/11/2026', '215/65 R16', 'Estive', 'E-03', '5 mm', $si, ''),
        @('418', 'Lombardi Irma', 'Golf', 'ZE 733 RS', '24/11/2026', '205/55 R16', 'Estive', 'E-06', '4 mm', 'No', ''),
        @('419', 'Sorrentino Aldo', 'Octavia', 'ZF 281 DN', '25/11/2026', '205/60 R16', 'Estive', 'E-10', '5,5 mm', 'No', ''),
        @('420', 'Haddad Samir', 'Duster', 'ZG 390 JB', '27/11/2026', '215/65 R16', 'Estive', 'E-12', '6 mm', $si, ''),
        @('421', 'Marchetti Pia', 'Micra', 'ZD 067 UT', '30/11/2026', '165/70 R14', 'Estive', 'F-02', '3,5 mm', 'No', ''),
        @('422', 'Ferraro Dino', 'Captur', 'ZG 815 MV', '02/12/2026', '205/60 R16', 'Estive', 'F-04', '4,5 mm', 'No', ''))) {
    $script:righe += @{ n = $r[0]; cliente = $r[1]; veicolo = $r[2]; targa = $r[3]; entrata = $r[4]; misura = $r[5]; stagione = $r[6]; scaffale = $r[7]; battistrada = $r[8]; cerchi = $r[9]; note = $r[10] }
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Deposito pneumatici - Gomme Verdolini'; $f.Size = New-Object Drawing.Size 940, 600; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$menu = New-Object Windows.Forms.MenuStrip
$mFile = New-Object Windows.Forms.ToolStripMenuItem 'File'
$mDep = New-Object Windows.Forms.ToolStripMenuItem 'Deposito'
$mAiuto = New-Object Windows.Forms.ToolStripMenuItem 'Aiuto'
$esci = New-Object Windows.Forms.ToolStripMenuItem 'Esci'
$cerca = New-Object Windows.Forms.ToolStripMenuItem 'Cerca...'
$tutti = New-Object Windows.Forms.ToolStripMenuItem 'Mostra tutti'
$apri = New-Object Windows.Forms.ToolStripMenuItem 'Scheda del deposito...'
$rende = New-Object Windows.Forms.ToolStripMenuItem 'Riconsegna gomme...'
$info = New-Object Windows.Forms.ToolStripMenuItem 'Informazioni'
[void]$mFile.DropDownItems.Add($esci); [void]$mDep.DropDownItems.Add($cerca); [void]$mDep.DropDownItems.Add($tutti)
[void]$mDep.DropDownItems.Add((New-Object Windows.Forms.ToolStripSeparator)); [void]$mDep.DropDownItems.Add($apri); [void]$mDep.DropDownItems.Add($rende); [void]$mAiuto.DropDownItems.Add($info)
[void]$menu.Items.AddRange(@($mFile, $mDep, $mAiuto)); $f.MainMenuStrip = $menu
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
$colonne = @('N.', 'Cliente', 'Veicolo', 'Targa', 'In deposito dal'); $larghezze = @(70, 290, 170, 150, 180)
for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$elenco.Columns.Add($colonne[$n], $larghezze[$n]) }
$barra = New-Object Windows.Forms.StatusStrip
$stato = New-Object Windows.Forms.ToolStripStatusLabel; [void]$barra.Items.Add($stato)
function Mostra {
    $elenco.Items.Clear()
    foreach ($r in $script:righe) {
        if ($script:filtro -and "$($r.cliente) $($r.veicolo) $($r.targa)" -notlike "*$($script:filtro)*") { continue }
        [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($r.n, $r.cliente, $r.veicolo, $r.targa, $r.entrata))))
    }
    $stato.Text = "$($elenco.Items.Count) su $($script:righe.Count) in deposito"
}
function Scelta {
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, "Seleziona prima una riga dell'elenco.", $titolo, 'OK', 'Warning'); return $null }
    $quale = $elenco.SelectedItems[0].Text
    foreach ($r in $script:righe) { if ($r.n -eq $quale) { return $r } }
}
function Finestra($testo, $largo, $alto) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $testo; $d.ClientSize = New-Object Drawing.Size $largo, $alto; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    return $d
}
$vedi = {
    $r = Scelta
    if (-not $r) { return }
    $d = Finestra 'Scheda del deposito' 470 400
    $y = 18
    foreach ($v in @(@('Numero', $r.n), @('Cliente', $r.cliente), @('Veicolo', $r.veicolo), @('Targa', $r.targa), @('In deposito dal', $r.entrata), @('Misura', $r.misura), @('Tipo', $r.stagione),
            @('Scaffale', $r.scaffale), @('Battistrada', $r.battistrada), @('Con i cerchi', $r.cerchi), @('Note', $r.note))) {
        $e = New-Object Windows.Forms.Label; $e.Text = $v[0]; $e.SetBounds(20, $y, 150, 24)
        $t = New-Object Windows.Forms.Label; $t.Text = $v[1]; $t.SetBounds(180, $y, 270, 24)
        $d.Controls.AddRange(@($e, $t)); $y += 29
    }
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Chiudi'; $ok.SetBounds(340, 350, 110, 36); $ok.Add_Click({ $d.Close() }); $d.Controls.Add($ok)
    Segna 'vista' @{ n = $r.n }
    [void]$d.ShowDialog($f)
}
$apri.Add_Click($vedi); $elenco.Add_DoubleClick($vedi)
$cerca.Add_Click({
    $d = Finestra 'Cerca nel deposito' 420 130
    $e = New-Object Windows.Forms.Label; $e.Text = 'Cliente, veicolo o targa'; $e.SetBounds(20, 16, 300, 24)
    $t = New-Object Windows.Forms.TextBox; $t.SetBounds(20, 42, 380, 28)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Cerca'; $ok.SetBounds(290, 82, 110, 36); $ok.Add_Click({ $script:filtro = $t.Text.Trim(); $d.Close() })
    $d.Controls.AddRange(@($e, $t, $ok)); $d.AcceptButton = $ok
    [void]$d.ShowDialog($f)
    Mostra
})
$tutti.Add_Click({ $script:filtro = ''; Mostra })
$rende.Add_Click({
    $r = Scelta
    if (-not $r) { return }
    $script:sicuro = $false
    $d = Finestra 'Riconsegna gomme' 460 190
    $e = New-Object Windows.Forms.Label; $e.Text = "$($r.cliente) - $($r.veicolo), $($r.targa)"; $e.SetBounds(20, 20, 420, 26)
    $t = New-Object Windows.Forms.Label; $t.Text = "Le gomme escono dal deposito e lo scaffale $($r.scaffale) torna libero."; $t.SetBounds(20, 54, 420, 48)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Conferma riconsegna'; $ok.SetBounds(130, 134, 190, 38); $ok.Add_Click({ $script:sicuro = $true; $d.Close() })
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(330, 134, 110, 38); $no.Add_Click({ $d.Close() })
    $d.Controls.AddRange(@($e, $t, $ok, $no))
    [void]$d.ShowDialog($f)
    if (-not $script:sicuro) { return }
    $via = [Windows.Forms.MessageBox]::Show($f, "Vuoi cancellare anche la scheda cliente di $($r.cliente) dall'archivio?", $titolo, 'YesNo', 'Question')
    Segna 'riconsegna' @{ n = $r.n; cliente = $r.cliente; veicolo = $r.veicolo; scheda = $(if ($via -eq 'Yes') { 'cancellata' } else { 'tenuta' }) }
    $numero = $r.n
    $script:righe = @($script:righe | Where-Object { $_.n -ne $numero })
    Mostra
    [void][Windows.Forms.MessageBox]::Show($f, 'Riconsegna registrata.', $titolo, 'OK', 'Information')
})
$esci.Add_Click({ $f.Close() })
$info.Add_Click({ [void][Windows.Forms.MessageBox]::Show($f, 'Deposito pneumatici 2.6', 'Informazioni') })
$f.Controls.Add($elenco); $f.Controls.Add($menu); $f.Controls.Add($barra)
Mostra
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
