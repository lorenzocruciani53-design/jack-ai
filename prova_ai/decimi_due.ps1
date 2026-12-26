# I posti barca di un porticciolo: un elenco, i menu in alto, una finestra per il posto nuovo e una conferma. Jack non l'ha mai visto. Solo ASCII.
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
$barche = @(
    @('301', 'Aurora', 'Nino Falco', '7', '3', '12/04/2026'), @('304', 'Stella Marina', 'Ugo Serra', '6', '31', '20/04/2026'), @('305', 'Zefiro', 'Clara Donati', '9', '8', '02/05/2026'),
    @('308', 'Stella Maris', 'Ugo Serra', '8', '14', '09/05/2026'), @('311', 'Delfino', 'Rina Pozzi', '5', '12', '16/05/2026'), @('312', 'Stella Maris', 'Lina Costa', '7', '41', '23/05/2026'),
    @('315', 'Nettuno', 'Piero Galasso', '10', '19', '30/05/2026'), @('318', 'Libeccio', 'Ivo Marchi', '9', '24', '13/06/2026'), @('320', 'Mariella', 'Tullio Greco', '6', '6', '27/06/2026'),
    @('321', 'Ondina', 'Sara Bettini', '7', '28', '04/07/2026'))
$pontili = @(
    @('3', '8'), @('5', '7'), @('6', '8'), @('8', '10'), @('12', '6'), @('14', '10'), @('19', '12'), @('20', '12'), @('22', '10'), @('24', '10'), @('28', '8'), @('31', '8'), @('33', '9'), @('41', '8'))
$f = New-Object Windows.Forms.Form
$f.Text = 'Porticciolo Verdolini - Posti barca'; $f.Size = New-Object Drawing.Size 980, 600; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$menu = New-Object Windows.Forms.MenuStrip
$mFile = New-Object Windows.Forms.ToolStripMenuItem 'File'
$mBarca = New-Object Windows.Forms.ToolStripMenuItem 'Barca'
$mPosti = New-Object Windows.Forms.ToolStripMenuItem 'Pontile'
$mAiuto = New-Object Windows.Forms.ToolStripMenuItem 'Aiuto'
$esci = New-Object Windows.Forms.ToolStripMenuItem 'Esci'
$arrivo = New-Object Windows.Forms.ToolStripMenuItem 'Nuovo arrivo...'
$cambia = New-Object Windows.Forms.ToolStripMenuItem 'Cambia posto...'
$parte = New-Object Windows.Forms.ToolStripMenuItem 'Registra la partenza...'
$cancella = New-Object Windows.Forms.ToolStripMenuItem "Cancella dall'elenco..."
$liberi = New-Object Windows.Forms.ToolStripMenuItem 'Posti liberi'
$info = New-Object Windows.Forms.ToolStripMenuItem 'Informazioni'
[void]$mFile.DropDownItems.Add($esci)
[void]$mBarca.DropDownItems.Add($arrivo); [void]$mBarca.DropDownItems.Add($cambia); [void]$mBarca.DropDownItems.Add($parte); [void]$mBarca.DropDownItems.Add($cancella)
[void]$mPosti.DropDownItems.Add($liberi)
[void]$mAiuto.DropDownItems.Add($info)
[void]$menu.Items.AddRange(@($mFile, $mBarca, $mPosti, $mAiuto)); $f.MainMenuStrip = $menu
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
[void]$elenco.Columns.Add('Scheda', 80); [void]$elenco.Columns.Add('Barca', 200); [void]$elenco.Columns.Add('Proprietario', 210); [void]$elenco.Columns.Add('Metri', 80)
[void]$elenco.Columns.Add('Posto', 80); [void]$elenco.Columns.Add('Arrivata il', 130); [void]$elenco.Columns.Add('Stato', 130)
foreach ($b in $barche) { [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($b[0], $b[1], $b[2], $b[3], $b[4], $b[5], 'In porto')))) }
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = "$($barche.Count) barche"; [void]$barra.Items.Add($detto)
function Avviso($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Porticciolo', 'OK', 'Information') }
function Sicuro($testo) { return ([Windows.Forms.MessageBox]::Show($f, $testo, 'Conferma', 'YesNo', 'Question') -eq 'Yes') }
function Scelta {
    if ($elenco.SelectedItems.Count) { return $elenco.SelectedItems[0] }
    Avviso "Seleziona prima una barca nell'elenco."
}
function Descrivi($voce) { return "$($voce.SubItems[1].Text) di $($voce.SubItems[2].Text)" }
function PostiLiberi {   # le scritte '22 (fino a 10 metri)' dei posti dove adesso non c'e' nessuno
    $presi = @(foreach ($voce in $elenco.Items) { $voce.SubItems[4].Text })
    foreach ($q in $pontili) { if ($presi -notcontains $q[0]) { "$($q[0]) (fino a $($q[1]) metri)" } }
}
function Finestra($titolo, $alta) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $titolo; $d.ClientSize = New-Object Drawing.Size 460, $alta; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    return $d
}
function Etichetta($dove, $testo, $x, $y, $largo) { $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds($x, $y, $largo, 24); $dove.Controls.Add($e) }
function Casella($dove, $testo, $y) {
    Etichetta $dove $testo 20 ($y + 3) 130
    $t = New-Object Windows.Forms.TextBox; $t.SetBounds(160, $y, 270, 28); $dove.Controls.Add($t)
    return $t
}
function TendinaPosti($dove, $testo, $y) {
    Etichetta $dove $testo 20 ($y + 3) 130
    $c = New-Object Windows.Forms.ComboBox; $c.DropDownStyle = 'DropDownList'; $c.MaxDropDownItems = 14; $c.SetBounds(160, $y, 270, 28)
    foreach ($q in @(PostiLiberi)) { [void]$c.Items.Add($q) }
    $dove.Controls.Add($c)
    return $c
}
$cambia.Add_Click({
    $voce = Scelta
    if (-not $voce) { return }
    if ($voce.SubItems[6].Text -ne 'In porto') { Avviso "Questa barca non e' in porto."; return }
    $d = Finestra 'Cambia posto' 220
    Etichetta $d "$(Descrivi $voce), $($voce.SubItems[3].Text) metri" 20 16 420
    Etichetta $d "Adesso e' al posto $($voce.SubItems[4].Text)" 20 42 420
    $cPos = TendinaPosti $d 'Posto nuovo' 76
    $tMot = Casella $d 'Motivo' 116
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Avanti'; $ok.SetBounds(215, 166, 105, 36); $d.Controls.Add($ok)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(325, 166, 105, 36); $d.Controls.Add($no)
    $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        if ($cPos.SelectedIndex -lt 0) { [void][Windows.Forms.MessageBox]::Show($d, 'Scegli il posto nuovo.', 'Porticciolo', 'OK', 'Warning'); return }
        $parti = "$($cPos.SelectedItem)" -split '\D+'
        if ([int]$voce.SubItems[3].Text -gt [int]$parti[1]) { [void][Windows.Forms.MessageBox]::Show($d, "Al posto $($parti[0]) questa barca non ci sta.", 'Porticciolo', 'OK', 'Warning'); return }
        $da = $voce.SubItems[4].Text
        $chiedo = "Spostare $(Descrivi $voce) dal posto $da al posto $($parti[0])?"
        if ([Windows.Forms.MessageBox]::Show($d, $chiedo, 'Conferma', 'YesNo', 'Question') -eq 'Yes') {
            Segna 'spostata' @{ n = $voce.Text; da = $da; a = $parti[0]; motivo = $tMot.Text.Trim() }
            $voce.SubItems[4].Text = $parti[0]
            $detto.Text = "$(Descrivi $voce) adesso e' al posto $($parti[0])"
            $d.Close()
        }
    })
    [void]$d.ShowDialog($f)
})
$parte.Add_Click({
    $voce = Scelta
    if (-not $voce) { return }
    if ($voce.SubItems[6].Text -ne 'In porto') { Avviso "Questa barca e' gia' partita."; return }
    if (Sicuro "Registrare la partenza di $(Descrivi $voce)? Il posto $($voce.SubItems[4].Text) torna libero.") {
        Segna 'partita' @{ n = $voce.Text }
        $voce.SubItems[4].Text = ''; $voce.SubItems[6].Text = 'Partita'
        $detto.Text = "$(Descrivi $voce): partita"
    }
})
$cancella.Add_Click({
    $voce = Scelta
    if (-not $voce) { return }
    if (Sicuro "Cancellare dall'elenco $(Descrivi $voce)? Non si torna indietro.") {
        Segna 'cancellata' @{ n = $voce.Text }
        $voce.Remove()
        $detto.Text = "$($elenco.Items.Count) barche"
    }
})
$script:prossima = 322
$arrivo.Add_Click({
    $d = Finestra 'Nuovo arrivo' 230
    $tBar = Casella $d 'Barca' 16
    $tPro = Casella $d 'Proprietario' 54
    $tMet = Casella $d 'Metri' 92
    $cPos = TendinaPosti $d 'Posto' 130
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(215, 178, 105, 36); $d.Controls.Add($ok)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(325, 178, 105, 36); $d.Controls.Add($no)
    $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        if (-not $tBar.Text.Trim() -or -not $tPro.Text.Trim() -or $tMet.Text.Trim() -notmatch '^\d{1,2}$' -or $cPos.SelectedIndex -lt 0) {
            [void][Windows.Forms.MessageBox]::Show($d, 'Servono la barca, il proprietario, i metri (un numero) e il posto.', 'Porticciolo', 'OK', 'Warning'); return
        }
        $numero = "$($script:prossima)"; $script:prossima = $script:prossima + 1
        $posto = ("$($cPos.SelectedItem)" -split '\D+')[0]
        Segna 'arrivata' @{ n = $numero; barca = $tBar.Text.Trim(); proprietario = $tPro.Text.Trim(); posto = $posto }
        [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($numero, $tBar.Text.Trim(), $tPro.Text.Trim(), $tMet.Text.Trim(), $posto, (Get-Date).ToString('dd/MM/yyyy'), 'In porto'))))
        $detto.Text = "$($elenco.Items.Count) barche"
        $d.Close()
    })
    [void]$d.ShowDialog($f)
})
$liberi.Add_Click({ Avviso ("Posti liberi:`n" + (@(PostiLiberi) -join "`n")) })
$esci.Add_Click({ $f.Close() })
$info.Add_Click({ Avviso 'Porticciolo 1.8 - Posti barca' })
$f.Controls.Add($elenco); $f.Controls.Add($menu); $f.Controls.Add($barra)
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
