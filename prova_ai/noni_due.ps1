# Il deposito degli oggetti smarriti: un elenco, i menu in alto e una conferma per ogni cosa. Jack non l'ha mai visto. Solo ASCII.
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
$oggetti = @(
    @('2291', 'Ombrello', 'Verde', 'Biblioteca comunale', '02/12/2026'), @('2294', 'Sciarpa', 'Rossa', 'Autobus 9', '03/12/2026'), @('2296', 'Zaino', 'Blu', 'Autobus 14', '05/12/2026'),
    @('2298', 'Ombrello', 'Nero', 'Autobus 14', '07/12/2026'), @('2303', 'Guanti', 'Verdi', 'Autobus 14', '10/12/2026'), @('2304', 'Ombrello', 'Verde', 'Autobus 41', '10/12/2026'),
    @('2307', 'Ombrello', 'Verde', 'Autobus 14', '11/12/2026'), @('2309', 'Occhiali da vista', 'Marrone', 'Stazione', '15/12/2026'), @('2312', 'Berretto', 'Grigio', 'Palazzetto dello sport', '18/12/2026'),
    @('2315', 'Mazzo di chiavi', 'Portachiavi giallo', 'Piazza del mercato', '19/12/2026'))
$f = New-Object Windows.Forms.Form
$f.Text = 'Oggetti smarriti - Deposito comunale'; $f.Size = New-Object Drawing.Size 980, 620; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$menu = New-Object Windows.Forms.MenuStrip
$mFile = New-Object Windows.Forms.ToolStripMenuItem 'File'
$mOgg = New-Object Windows.Forms.ToolStripMenuItem 'Oggetto'
$mAiuto = New-Object Windows.Forms.ToolStripMenuItem 'Aiuto'
$esci = New-Object Windows.Forms.ToolStripMenuItem 'Esci'
$nuovo = New-Object Windows.Forms.ToolStripMenuItem 'Nuovo oggetto trovato...'
$rendi = New-Object Windows.Forms.ToolStripMenuItem 'Restituisci al proprietario...'
$riporta = New-Object Windows.Forms.ToolStripMenuItem 'Rimetti in deposito'
$dona = New-Object Windows.Forms.ToolStripMenuItem 'Manda in beneficenza'
$elimina = New-Object Windows.Forms.ToolStripMenuItem "Elimina dall'elenco"
$info = New-Object Windows.Forms.ToolStripMenuItem 'Informazioni'
[void]$mFile.DropDownItems.Add($esci)
[void]$mOgg.DropDownItems.Add($nuovo); [void]$mOgg.DropDownItems.Add($rendi); [void]$mOgg.DropDownItems.Add($riporta); [void]$mOgg.DropDownItems.Add($dona); [void]$mOgg.DropDownItems.Add($elimina)
[void]$mAiuto.DropDownItems.Add($info)
[void]$menu.Items.AddRange(@($mFile, $mOgg, $mAiuto)); $f.MainMenuStrip = $menu
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
[void]$elenco.Columns.Add('Numero', 80); [void]$elenco.Columns.Add('Oggetto', 160); [void]$elenco.Columns.Add('Colore', 140); [void]$elenco.Columns.Add('Trovato', 190)
[void]$elenco.Columns.Add('Il giorno', 100); [void]$elenco.Columns.Add('Stato', 120); [void]$elenco.Columns.Add('Ritirato da', 150)
foreach ($r in $oggetti) { [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($r[0], $r[1], $r[2], $r[3], $r[4], 'In deposito', '')))) }
$barra = New-Object Windows.Forms.StatusStrip
$detto = New-Object Windows.Forms.ToolStripStatusLabel; $detto.Text = "$($oggetti.Count) oggetti"; [void]$barra.Items.Add($detto)
function Avviso($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Oggetti smarriti', 'OK', 'Information') }
function Sicuro($testo) { return ([Windows.Forms.MessageBox]::Show($f, $testo, 'Conferma', 'YesNo', 'Question') -eq 'Yes') }
function Scelto {
    if ($elenco.SelectedItems.Count) { return $elenco.SelectedItems[0] }
    Avviso "Seleziona prima un oggetto nell'elenco."
}
function Descrivi($v) { return "n. $($v.Text), $($v.SubItems[1].Text) $($v.SubItems[2].Text), $($v.SubItems[3].Text)" }
function Finestra($titolo, $alta) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $titolo; $d.ClientSize = New-Object Drawing.Size 460, $alta; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    return $d
}
function Riga($d, $testo, $y) {
    $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds(20, ($y + 3), 130, 24); $d.Controls.Add($e)
    $t = New-Object Windows.Forms.TextBox; $t.SetBounds(160, $y, 270, 28); $d.Controls.Add($t)
    return $t
}
$rendi.Add_Click({
    $v = Scelto
    if (-not $v) { return }
    if ($v.SubItems[5].Text -ne 'In deposito') { Avviso "Questo oggetto non e' in deposito."; return }
    $d = Finestra 'Restituisci al proprietario' 220
    $che = New-Object Windows.Forms.Label; $che.Text = Descrivi $v; $che.SetBounds(20, 18, 420, 24); $d.Controls.Add($che)
    $chi = Riga $d 'Ritirato da' 58
    $eg = New-Object Windows.Forms.Label; $eg.Text = 'Giorno del ritiro'; $eg.SetBounds(20, 101, 130, 24); $d.Controls.Add($eg)
    $quando = New-Object Windows.Forms.DateTimePicker; $quando.Format = 'Custom'; $quando.CustomFormat = 'dd/MM/yyyy'; $quando.SetBounds(160, 98, 150, 28); $d.Controls.Add($quando)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Avanti'; $ok.SetBounds(210, 160, 105, 36)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(325, 160, 105, 36); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $nome = $chi.Text.Trim()
        if (-not $nome) { [void][Windows.Forms.MessageBox]::Show($d, "Scrivi chi ha ritirato l'oggetto.", 'Oggetti smarriti', 'OK', 'Warning'); return }
        $chiedo = "Segnare come restituito a ${nome}?`n$(Descrivi $v)"
        if ([Windows.Forms.MessageBox]::Show($d, $chiedo, 'Conferma', 'YesNo', 'Question') -eq 'Yes') {
            Segna 'restituito' @{ n = $v.Text; chi = $nome; giorno = $quando.Value.ToString('yyyy-MM-dd'); oggi = (Get-Date).ToString('yyyy-MM-dd') }
            $v.SubItems[5].Text = 'Restituito'; $v.SubItems[6].Text = $nome
            $detto.Text = "Oggetto n. $($v.Text) restituito a $nome."
            $d.Close()
        }
    })
    $d.Controls.AddRange(@($ok, $no))
    [void]$d.ShowDialog($f)
})
$riporta.Add_Click({
    $v = Scelto
    if (-not $v) { return }
    if ($v.SubItems[5].Text -eq 'In deposito') { Avviso "Questo oggetto e' gia' in deposito."; return }
    if (Sicuro "Rimettere in deposito l'oggetto $(Descrivi $v)?") {
        Segna 'riportato' @{ n = $v.Text }
        $v.SubItems[5].Text = 'In deposito'; $v.SubItems[6].Text = ''
        $detto.Text = "Oggetto n. $($v.Text) di nuovo in deposito."
    }
})
$dona.Add_Click({
    $v = Scelto
    if (-not $v) { return }
    if (Sicuro "Mandare in beneficenza l'oggetto $(Descrivi $v)?") {
        Segna 'donato' @{ n = $v.Text }
        $v.SubItems[5].Text = 'Beneficenza'
        $detto.Text = "Oggetto n. $($v.Text) in beneficenza."
    }
})
$elimina.Add_Click({
    $v = Scelto
    if (-not $v) { return }
    if (Sicuro "Eliminare dall'elenco l'oggetto $(Descrivi $v)? Non si torna indietro.") {
        Segna 'eliminato' @{ n = $v.Text }
        $v.Remove()
        $detto.Text = "$($elenco.Items.Count) oggetti"
    }
})
$nuovo.Add_Click({
    $d = Finestra 'Nuovo oggetto trovato' 210
    $tOgg = Riga $d 'Oggetto' 20; $tCol = Riga $d 'Colore' 60; $tDov = Riga $d 'Trovato' 100
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(210, 154, 105, 36)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(325, 154, 105, 36); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        if (-not $tOgg.Text.Trim()) { [void][Windows.Forms.MessageBox]::Show($d, "Scrivi che oggetto e'.", 'Oggetti smarriti', 'OK', 'Warning'); return }
        $n = "$(2316 + $elenco.Items.Count - $oggetti.Count)"
        Segna 'nuovo' @{ n = $n; oggetto = $tOgg.Text.Trim(); colore = $tCol.Text.Trim(); trovato = $tDov.Text.Trim() }
        [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($n, $tOgg.Text.Trim(), $tCol.Text.Trim(), $tDov.Text.Trim(), (Get-Date).ToString('dd/MM/yyyy'), 'In deposito', ''))))
        $detto.Text = "Oggetto n. $n in deposito."
        $d.Close()
    })
    $d.Controls.AddRange(@($ok, $no))
    [void]$d.ShowDialog($f)
})
$esci.Add_Click({ $f.Close() })
$info.Add_Click({ Avviso 'Oggetti smarriti 2.3 - Deposito comunale' })
$f.Controls.Add($elenco); $f.Controls.Add($menu); $f.Controls.Add($barra)
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
