# Le schede di una sartoria: se ne vede una per volta, si va avanti e indietro o si cerca, e quello che si scrive vale solo dopo Registra. Jack non l'ha mai vista. Solo ASCII.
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
$lavori = @(
    @{ n = '1'; nome = 'Berta Colli'; telefono = '333 5550161'; capo = 'Tailleur'; tessuto = 'Lana grigia'; torace = '96'; vita = '80'; fianchi = '104'; manica = '58'; prova = '12/01/2027'; ritiro = 'In negozio'; fodera = $true },
    @{ n = '2'; nome = 'Olga Ferrero'; telefono = '333 5550162'; capo = 'Gonna'; tessuto = 'Velluto verde'; torace = '92'; vita = '78'; fianchi = '101'; manica = '60'; prova = '19/01/2027'; ritiro = 'A domicilio'; fodera = $true },
    @{ n = '3'; nome = 'Livio Ruggeri'; telefono = '333 5550163'; capo = 'Panciotto'; tessuto = 'Cotone nero'; torace = '108'; vita = '99'; fianchi = '110'; manica = '64'; prova = '14/01/2027'; ritiro = 'In negozio'; fodera = $false },
    @{ n = '4'; nome = 'Olga Ferreri'; telefono = '333 5550164'; capo = 'Cappotto'; tessuto = 'Lana blu'; torace = '90'; vita = '74'; fianchi = '98'; manica = '59'; prova = '14/01/2027'; ritiro = 'In negozio'; fodera = $true },
    @{ n = '5'; nome = 'Dino Ferrero'; telefono = '333 5550165'; capo = 'Giacca'; tessuto = 'Lino beige'; torace = '102'; vita = '91'; fianchi = '103'; manica = '63'; prova = '26/01/2027'; ritiro = 'In negozio'; fodera = $false },
    @{ n = '6'; nome = 'Ines Taddei'; telefono = '333 5550166'; capo = 'Cappotto'; tessuto = 'Lana cammello'; torace = '94'; vita = '79'; fianchi = '102'; manica = '58'; prova = '21/01/2027'; ritiro = 'A domicilio'; fodera = $true },
    @{ n = '7'; nome = 'Olga Ferrero'; telefono = '333 5550162'; capo = 'Cappotto'; tessuto = 'Lana bordeaux'; torace = '92'; vita = '74'; fianchi = '101'; manica = '60'; prova = '14/01/2027'; ritiro = 'In negozio'; fodera = $true },
    @{ n = '8'; nome = 'Renzo Pavan'; telefono = '333 5550168'; capo = 'Pantaloni'; tessuto = 'Lana grigia'; torace = '100'; vita = '88'; fianchi = '102'; manica = '62'; prova = '28/01/2027'; ritiro = 'In negozio'; fodera = $false })
$script:qui = 0
$f = New-Object Windows.Forms.Form
$f.Text = 'Sartoria Verdolini - Schede dei lavori'; $f.Size = New-Object Drawing.Size 760, 520; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
# --- in alto si cerca e si gira fra le schede
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 96
$eCer = New-Object Windows.Forms.Label; $eCer.Text = 'Cerca cliente'; $eCer.SetBounds(12, 15, 100, 24); $alto.Controls.Add($eCer)
$tCer = New-Object Windows.Forms.TextBox; $tCer.SetBounds(116, 12, 210, 28); $alto.Controls.Add($tCer)
$trova = New-Object Windows.Forms.Button; $trova.Text = 'Trova'; $trova.SetBounds(334, 10, 90, 32); $alto.Controls.Add($trova)
$indietro = New-Object Windows.Forms.Button; $indietro.Text = '< Precedente'; $indietro.SetBounds(460, 10, 125, 32); $alto.Controls.Add($indietro)
$avanti = New-Object Windows.Forms.Button; $avanti.Text = 'Successiva >'; $avanti.SetBounds(593, 10, 125, 32); $alto.Controls.Add($avanti)
$titolo = New-Object Windows.Forms.Label; $titolo.Font = New-Object Drawing.Font 'Segoe UI', 13; $titolo.SetBounds(12, 56, 700, 30); $alto.Controls.Add($titolo)
# --- in mezzo la scheda, divisa in tre
$pagine = New-Object Windows.Forms.TabControl; $pagine.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Cliente'; $p2 = New-Object Windows.Forms.TabPage 'Misure'; $p3 = New-Object Windows.Forms.TabPage 'Lavoro'
[void]$pagine.TabPages.AddRange(@($p1, $p2, $p3))
function Etichetta($dove, $testo, $y) { $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds(24, ($y + 3), 150, 24); $dove.Controls.Add($e) }
function Casella($dove, $testo, $y, $largo) {
    Etichetta $dove $testo $y
    $t = New-Object Windows.Forms.TextBox; $t.SetBounds(184, $y, $largo, 28); $dove.Controls.Add($t)
    return $t
}
$tNom = Casella $p1 'Nome' 24 320
$tTel = Casella $p1 'Telefono' 66 200
$tTor = Casella $p2 'Torace (cm)' 24 80
$tVit = Casella $p2 'Vita (cm)' 66 80
$tFia = Casella $p2 'Fianchi (cm)' 108 80
$tMan = Casella $p2 'Manica (cm)' 150 80
$tCap = Casella $p3 'Capo' 24 260
$tTes = Casella $p3 'Tessuto' 66 260
Etichetta $p3 'Prova il' 108
$dPro = New-Object Windows.Forms.DateTimePicker; $dPro.Format = 'Custom'; $dPro.CustomFormat = 'dd/MM/yyyy'; $dPro.SetBounds(184, 108, 150, 28); $p3.Controls.Add($dPro)
Etichetta $p3 'Consegna' 150
$cRit = New-Object Windows.Forms.ComboBox; $cRit.DropDownStyle = 'DropDownList'; $cRit.SetBounds(184, 150, 200, 28); $p3.Controls.Add($cRit)
foreach ($voce in 'In negozio', 'A domicilio') { [void]$cRit.Items.Add($voce) }
$cFod = New-Object Windows.Forms.CheckBox; $cFod.Text = 'Con la fodera'; $cFod.SetBounds(184, 192, 200, 28); $p3.Controls.Add($cFod)
# --- in basso si registra
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$registra = New-Object Windows.Forms.Button; $registra.Text = 'Registra'; $registra.SetBounds(12, 9, 130, 38); $basso.Controls.Add($registra)
$rimetti = New-Object Windows.Forms.Button; $rimetti.Text = "Rimetti com'era"; $rimetti.SetBounds(152, 9, 160, 38); $basso.Controls.Add($rimetti)
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = 'Pronto'; [void]$barra.Items.Add($detto)
function Avviso($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Sartoria', 'OK', 'Warning') }
function Scritta {   # quello che si legge adesso nelle caselle
    return @{
        n = $lavori[$script:qui].n; nome = $tNom.Text.Trim(); telefono = $tTel.Text.Trim(); capo = $tCap.Text.Trim(); tessuto = $tTes.Text.Trim(); torace = $tTor.Text.Trim(); vita = $tVit.Text.Trim()
        fianchi = $tFia.Text.Trim(); manica = $tMan.Text.Trim(); prova = $dPro.Value.ToString('dd/MM/yyyy', $inv); ritiro = "$($cRit.SelectedItem)"; fodera = $cFod.Checked
    }
}
function Mostra {   # riempie le caselle con la scheda di adesso
    $s = $lavori[$script:qui]
    $tNom.Text = $s.nome; $tTel.Text = $s.telefono; $tCap.Text = $s.capo; $tTes.Text = $s.tessuto
    $tTor.Text = $s.torace; $tVit.Text = $s.vita; $tFia.Text = $s.fianchi; $tMan.Text = $s.manica
    $dPro.Value = [DateTime]::ParseExact($s.prova, 'dd/MM/yyyy', $inv)
    $cRit.SelectedItem = $s.ritiro
    $cFod.Checked = $s.fodera
    $titolo.Text = "$($s.nome) - $($s.capo)"
    $detto.Text = "Scheda $($script:qui + 1) di $($lavori.Count)"
}
function Cambiata {
    $s = $lavori[$script:qui]; $ora = Scritta
    foreach ($k in @($s.Keys)) { if ("$($ora[$k])" -cne "$($s[$k])") { return $true } }
    return $false
}
function Registrata {   # la scrive nel registro e dice se c'e' riuscita
    $ora = Scritta
    if (-not $ora.nome -or -not $ora.capo) { Avviso 'Il nome e il capo non possono restare vuoti.'; return $false }
    foreach ($k in 'torace', 'vita', 'fianchi', 'manica') { if ($ora[$k] -notmatch '^\d{2,3}([.,]5)?$') { Avviso "Le misure vanno scritte in centimetri, solo il numero: guarda $k."; return $false } }
    $s = $lavori[$script:qui]
    foreach ($k in @($ora.Keys)) { $s[$k] = $ora[$k] }
    Segna 'scheda' $s
    $titolo.Text = "$($s.nome) - $($s.capo)"
    $detto.Text = "Scheda $($script:qui + 1) di $($lavori.Count): registrata"
    return $true
}
function SiPuoLasciare {   # se c'e' qualcosa di scritto e non registrato, chiede che cosa farne
    if (-not (Cambiata)) { return $true }
    $risposta = [Windows.Forms.MessageBox]::Show($f, 'Questa scheda e'' stata cambiata. Registrare le modifiche?', 'Sartoria', 'YesNoCancel', 'Question')
    if ($risposta -eq 'Yes') { return (Registrata) }
    return ($risposta -eq 'No')
}
function Vai($quale) {
    if (-not (SiPuoLasciare)) { return }
    $script:qui = ($quale + $lavori.Count) % $lavori.Count
    Mostra
}
function Cerca {   # la prossima scheda, dopo questa, che ha quel nome
    $chi = $tCer.Text.Trim()
    if (-not $chi) { return }
    for ($i = 1; $i -le $lavori.Count; $i++) {
        $k = ($script:qui + $i) % $lavori.Count
        if ($lavori[$k].nome -like "*$chi*") { Vai $k; return }
    }
    Avviso "Nessuna scheda col nome $chi."
}
$trova.Add_Click({ Cerca })
$tCer.Add_KeyDown({ if ($_.KeyCode -eq 'Return') { $_.SuppressKeyPress = $true; Cerca } })
$indietro.Add_Click({ Vai ($script:qui - 1) })
$avanti.Add_Click({ Vai ($script:qui + 1) })
$registra.Add_Click({ [void](Registrata) })
$rimetti.Add_Click({ Mostra })
$f.Add_FormClosing({ if (-not (SiPuoLasciare)) { $_.Cancel = $true } })
foreach ($s in $lavori) { Segna 'era' $s }
$f.Controls.Add($pagine); $f.Controls.Add($alto); $f.Controls.Add($basso); $f.Controls.Add($barra)
Mostra
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
