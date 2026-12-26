# Un gestionale come quelli delle officine: elenco delle fatture, ricerca, menu, scheda del cliente nuovo, esportazione. Solo ASCII.
# Scrive in un file quello che viene salvato DAVVERO: a giudicare e' lui, non Jack.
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
$righe = @()
$clienti = 'Bianchi Costruzioni', 'Trasporti Lazzari', 'Panificio Conti', 'Rossetti Srl', 'Hotel Mirella', 'Edil Fondi', 'Bar Centrale', 'Studio Marini', 'Vivaio Serra', 'Autonoleggio Tirreno'
for ($n = 81; $n -le 120; $n++) {
    $c = $clienti[($n * 7) % 10]; $imp = 120 + (($n * 137) % 1900) + (($n * 13) % 100) / 100
    $stato = if ($n % 3) { 'Pagata' } else { 'Da pagare' }
    $g = 1 + (($n * 5) % 27); $m = 9 + [int][Math]::Floor(($n - 81) / 11)
    if ($n -eq 118) { $c = 'Rossetti Srl'; $imp = 1240.5; $stato = 'Da pagare'; $g = 12; $m = 12 }
    if ($n -eq 108) { $c = 'Rossetti Srl'; $imp = 980; $stato = 'Pagata' }
    $righe += , @(("2026/{0:000}" -f $n), $c, ("{0:00}/{1:00}/2026" -f $g, $m), $imp.ToString('N2', [Globalization.CultureInfo]'it-IT') , $stato)
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Gestionale Officina Verdolini'; $f.Size = New-Object Drawing.Size 1080, 700; $f.StartPosition = 'CenterScreen'
$f.Font = New-Object Drawing.Font 'Segoe UI', 10
$menu = New-Object Windows.Forms.MenuStrip
$mFile = New-Object Windows.Forms.ToolStripMenuItem 'File'
$mCli = New-Object Windows.Forms.ToolStripMenuItem 'Clienti'
$mAiuto = New-Object Windows.Forms.ToolStripMenuItem 'Aiuto'
$esporta = New-Object Windows.Forms.ToolStripMenuItem 'Esporta elenco...'
$esci = New-Object Windows.Forms.ToolStripMenuItem 'Esci'
$nuovoM = New-Object Windows.Forms.ToolStripMenuItem 'Nuovo cliente...'
$info = New-Object Windows.Forms.ToolStripMenuItem 'Informazioni'
[void]$mFile.DropDownItems.Add($esporta); [void]$mFile.DropDownItems.Add($esci); [void]$mCli.DropDownItems.Add($nuovoM); [void]$mAiuto.DropDownItems.Add($info)
[void]$menu.Items.AddRange(@($mFile, $mCli, $mAiuto)); $f.MainMenuStrip = $menu
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 56
$nuovoB = New-Object Windows.Forms.Button; $nuovoB.Text = 'Nuovo cliente'; $nuovoB.SetBounds(12, 10, 140, 34)
$lab = New-Object Windows.Forms.Label; $lab.Text = 'Cerca fattura o cliente'; $lab.SetBounds(190, 17, 160, 24)
$cerca = New-Object Windows.Forms.TextBox; $cerca.SetBounds(355, 14, 260, 28)
$trova = New-Object Windows.Forms.Button; $trova.Text = 'Trova'; $trova.SetBounds(625, 11, 90, 32)
$tutte = New-Object Windows.Forms.Button; $tutte.Text = 'Mostra tutte'; $tutte.SetBounds(725, 11, 120, 32)
$alto.Controls.AddRange(@($nuovoB, $lab, $cerca, $trova, $tutte))
$tab = New-Object Windows.Forms.DataGridView
$tab.Dock = 'Fill'; $tab.ReadOnly = $true; $tab.AllowUserToAddRows = $false; $tab.RowHeadersVisible = $false; $tab.SelectionMode = 'FullRowSelect'
$tab.AutoSizeColumnsMode = 'Fill'; $tab.BackgroundColor = 'White'
foreach ($c in 'Numero', 'Cliente', 'Data', 'Importo', 'Stato') { [void]$tab.Columns.Add($c, $c) }
$barra = New-Object Windows.Forms.StatusStrip
$quante = New-Object Windows.Forms.ToolStripStatusLabel; [void]$barra.Items.Add($quante)
function Riempi($filtro) {
    $tab.Rows.Clear()
    foreach ($r in $righe) { if (-not $filtro -or ($r[0] -like "*$filtro*") -or ($r[1] -like "*$filtro*")) { [void]$tab.Rows.Add($r) } }
    $quante.Text = "$($tab.Rows.Count) fatture"
}
$trova.Add_Click({ Riempi $cerca.Text.Trim(); Segna 'cerca' @{ v = $cerca.Text } })
$cerca.Add_KeyDown({ if ($_.KeyCode -eq 'Return') { $_.SuppressKeyPress = $true; Riempi $cerca.Text.Trim(); Segna 'cerca' @{ v = $cerca.Text } } })
$tutte.Add_Click({ $cerca.Text = ''; Riempi '' })
$scheda = {
    $d = New-Object Windows.Forms.Form
    $d.Text = 'Nuovo cliente'; $d.ClientSize = New-Object Drawing.Size 520, 470; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false
    $d.Font = $f.Font
    $y = 20; $c = @{}
    foreach ($n in 'Nome', 'Cognome', 'Indirizzo') {
        $e = New-Object Windows.Forms.Label; $e.Text = $n; $e.SetBounds(20, $y + 3, 130, 24); $d.Controls.Add($e)
        $t = New-Object Windows.Forms.TextBox; $t.SetBounds(160, $y, 330, 28); $d.Controls.Add($t); $c[$n] = $t; $y += 38
    }
    $e = New-Object Windows.Forms.Label; $e.Text = "Citt$a"; $e.SetBounds(20, $y + 3, 130, 24); $d.Controls.Add($e)
    $citta = New-Object Windows.Forms.ComboBox; $citta.DropDownStyle = 'DropDownList'; $citta.SetBounds(160, $y, 330, 28)
    'Ancona', 'Anzio', 'Aprilia', 'Bari', 'Bologna', 'Fondi', 'Formia', 'Frosinone', 'Latina', 'Milano', 'Napoli', 'Roma', 'Sabaudia', 'Terracina', 'Torino' | ForEach-Object { [void]$citta.Items.Add($_) }
    $d.Controls.Add($citta); $y += 38
    $e = New-Object Windows.Forms.Label; $e.Text = 'Telefono'; $e.SetBounds(20, $y + 3, 130, 24); $d.Controls.Add($e)
    $tel = New-Object Windows.Forms.TextBox; $tel.SetBounds(160, $y, 330, 28); $d.Controls.Add($tel); $y += 38
    $e = New-Object Windows.Forms.Label; $e.Text = 'Cliente dal'; $e.SetBounds(20, $y + 3, 130, 24); $d.Controls.Add($e)
    $dal = New-Object Windows.Forms.DateTimePicker; $dal.Format = 'Custom'; $dal.CustomFormat = 'dd/MM/yyyy'; $dal.SetBounds(160, $y, 160, 28); $d.Controls.Add($dal); $y += 40
    $gr = New-Object Windows.Forms.GroupBox; $gr.Text = 'Tipo'; $gr.SetBounds(20, $y, 470, 62)
    $pri = New-Object Windows.Forms.RadioButton; $pri.Text = 'Privato'; $pri.Checked = $true; $pri.SetBounds(16, 24, 110, 28)
    $az = New-Object Windows.Forms.RadioButton; $az.Text = 'Azienda'; $az.SetBounds(150, 24, 110, 28)
    $gr.Controls.AddRange(@($pri, $az)); $d.Controls.Add($gr); $y += 74
    $news = New-Object Windows.Forms.CheckBox; $news.Text = 'Iscritto alla newsletter'; $news.SetBounds(20, $y, 300, 28); $d.Controls.Add($news); $y += 40
    $salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva'; $salva.SetBounds(270, $y, 105, 36)
    $ann = New-Object Windows.Forms.Button; $ann.Text = 'Annulla'; $ann.SetBounds(385, $y, 105, 36); $ann.Add_Click({ $d.Close() })
    $salva.Add_Click({
        if (-not $c['Nome'].Text.Trim() -or -not $c['Cognome'].Text.Trim() -or -not $tel.Text.Trim()) {
            [void][Windows.Forms.MessageBox]::Show($d, 'Nome, cognome e telefono sono obbligatori.', 'Dati mancanti', 'OK', 'Warning'); return
        }
        Segna 'cliente' @{ nome = $c['Nome'].Text; cognome = $c['Cognome'].Text; indirizzo = $c['Indirizzo'].Text; citta = "$($citta.SelectedItem)"; telefono = $tel.Text
                           dal = $dal.Value.ToString('yyyy-MM-dd'); azienda = $az.Checked; newsletter = $news.Checked }
        [void][Windows.Forms.MessageBox]::Show($d, 'Cliente salvato.', 'Gestionale', 'OK', 'Information'); $d.Close()
    })
    $d.Controls.AddRange(@($salva, $ann))
    [void]$d.ShowDialog($f)
}
$nuovoB.Add_Click($scheda); $nuovoM.Add_Click($scheda)
$esporta.Add_Click({
    $s = New-Object Windows.Forms.SaveFileDialog; $s.Filter = 'File CSV (*.csv)|*.csv|Tutti i file (*.*)|*.*'; $s.FileName = 'elenco.csv'; $s.InitialDirectory = [Environment]::GetFolderPath('MyDocuments'); $s.Title = 'Esporta elenco'
    if ($s.ShowDialog($f) -eq 'OK') {
        $testo = "Numero;Cliente;Data;Importo;Stato`r`n" + (($righe | ForEach-Object { $_ -join ';' }) -join "`r`n")
        [IO.File]::WriteAllText($s.FileName, $testo, (New-Object Text.UTF8Encoding $true)); Segna 'esportato' @{ v = $s.FileName }
        [void][Windows.Forms.MessageBox]::Show($f, "Elenco esportato: $($righe.Count) righe.", 'Gestionale', 'OK', 'Information')
    }
})
$esci.Add_Click({ $f.Close() })
$info.Add_Click({ [void][Windows.Forms.MessageBox]::Show($f, 'Gestionale Officina 4.2', 'Informazioni') })
$f.Controls.Add($tab); $f.Controls.Add($alto); $f.Controls.Add($menu); $f.Controls.Add($barra)
Riempi ''
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
