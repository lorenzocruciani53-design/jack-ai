# Un gestionale come quelli delle officine: 300 fatture in una tabella, la data di consegna, un menu chiuso e un vero «Salva con nome». Solo ASCII.
# Scrive nel registro quello che succede DAVVERO: a giudicare e' lui, non Jack.
param([string]$Titolo, [string]$Colore, [string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$clienti = 'Bianchi Costruzioni', 'Trasporti Lazzari', 'Panificio Conti', 'Rossetti Srl', 'Hotel Mirella', 'Edil Fondi', 'Bar Centrale'
$quante = [int]$(if ($env:RIGHE) { $env:RIGHE } else { 300 })
$f = New-Object Windows.Forms.Form
$f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$f.SetBounds([int]$env:FINESTRA_X, [int]$env:FINESTRA_Y, 860, 560)
$menu = New-Object Windows.Forms.MenuStrip
$archivio = New-Object Windows.Forms.ToolStripMenuItem 'Archivio'
$esporta = New-Object Windows.Forms.ToolStripMenuItem 'Esporta elenco...'
$nuovo = New-Object Windows.Forms.ToolStripMenuItem 'Nuovo cliente...'
[void]$archivio.DropDownItems.Add($esporta); [void]$archivio.DropDownItems.Add($nuovo); [void]$menu.Items.Add($archivio); $f.MainMenuStrip = $menu
# Una scheda che tiene fermo il programma finche' non si chiude, con una tendina e un campo che ci vuole.
$nuovo.Add_Click({
    $c = New-Object Windows.Forms.Form; $c.Text = 'Scheda cliente'; $c.StartPosition = 'CenterParent'; $c.Font = $f.Font; $c.ClientSize = New-Object Drawing.Size 420, 190
    $ln = New-Object Windows.Forms.Label; $ln.Text = 'Nome'; $ln.SetBounds(16, 20, 90, 24)
    $script:nome = New-Object Windows.Forms.TextBox; $script:nome.SetBounds(120, 16, 270, 28)
    $lc = New-Object Windows.Forms.Label; $lc.Text = 'Paese'; $lc.SetBounds(16, 64, 90, 24)
    $script:paese = New-Object Windows.Forms.ComboBox; $script:paese.DropDownStyle = 'DropDownList'; $script:paese.SetBounds(120, 60, 270, 28)
    foreach ($p in 'Latina', 'Fondi', 'Sabaudia', 'Terracina') { [void]$script:paese.Items.Add($p) }
    $salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva'; $salva.SetBounds(290, 130, 100, 32)
    $salva.Add_Click({
        if (-not $script:nome.Text.Trim()) { Segna 'rifiutato' @{ v = 1 }; [void][Windows.Forms.MessageBox]::Show($c, 'Il nome non va lasciato vuoto: campo obbligatorio.', 'Dati mancanti') }
        else { Segna 'cliente' @{ v = $script:nome.Text + '|' + [string]$script:paese.SelectedItem }; $c.Close() }
    })
    $c.Controls.AddRange(@($ln, $script:nome, $lc, $script:paese, $salva))
    Segna 'scheda' @{ v = 'aperta' }; [void]$c.ShowDialog($f); Segna 'scheda' @{ v = 'chiusa' }
})
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 50
$l = New-Object Windows.Forms.Label; $l.Text = 'Consegna'; $l.SetBounds(12, 14, 90, 24)
$data = New-Object Windows.Forms.DateTimePicker; $data.Format = 'Custom'; $data.CustomFormat = 'dd/MM/yyyy'; $data.SetBounds(110, 10, 150, 28)
$data.Add_ValueChanged({ Segna 'data' @{ v = $data.Value.ToString('yyyy-MM-dd') } })
# Due cose che aprono una domanda col titolo del programma: un pulsante vero, e una scritta da cliccare che non ha una finestra sua.
$controlla = New-Object Windows.Forms.Button; $controlla.Text = '&Controlla'; $controlla.SetBounds(290, 10, 110, 28)
$controlla.Add_Click({ Segna 'controllo' @{ v = 'aperto' }; $r = [Windows.Forms.MessageBox]::Show($f, 'Trecento fatture controllate. Le segno come viste?', $Titolo, 'YesNo'); Segna 'controllo' @{ v = [string]$r } })
$dettagli = New-Object Windows.Forms.LinkLabel; $dettagli.Text = 'Dettagli'; $dettagli.SetBounds(420, 14, 90, 24)
$dettagli.Add_LinkClicked({ Segna 'dettagli' @{ v = 'aperto' }; [void][Windows.Forms.MessageBox]::Show($f, 'Nessuna fattura scaduta.', $Titolo); Segna 'dettagli' @{ v = 'chiuso' } })
# Uno che lavora per un po' senza ascoltare nessuno.
$ricalcola = New-Object Windows.Forms.Button; $ricalcola.Text = 'Ricalcola tutto'; $ricalcola.SetBounds(520, 10, 150, 28)
$ricalcola.Add_Click({ Segna 'ricalcolo' @{ v = 'comincia' }; [Threading.Thread]::Sleep(14000); Segna 'ricalcolo' @{ v = 'finito' }; $f.Text = $Titolo + ' - ricalcolato' })
$alto.Controls.AddRange(@($l, $data, $controlla, $dettagli, $ricalcola))
if ($env:LISTA) {
    $tab = New-Object Windows.Forms.ListView; $tab.View = 'Details'; $tab.FullRowSelect = $true; $tab.HideSelection = $false
    foreach ($c in 'Numero', 'Cliente', 'Data', 'Importo') { [void]$tab.Columns.Add($c, 180) }
    for ($n = 1; $n -le $quante; $n++) {
        $i = New-Object Windows.Forms.ListViewItem ("2026/{0:000}" -f $n)
        [void]$i.SubItems.Add($clienti[$n % 7]); [void]$i.SubItems.Add(("{0:00}/11/2026" -f (1 + $n % 28))); [void]$i.SubItems.Add("$($n * 10),50"); [void]$tab.Items.Add($i)
    }
    $tab.Add_SelectedIndexChanged({ if ($tab.SelectedItems.Count) { Segna 'scelta' @{ v = $tab.SelectedItems[0].Text } } })
} else {
    $tab = New-Object Windows.Forms.DataGridView
    $tab.ReadOnly = $true; $tab.AllowUserToAddRows = $false; $tab.RowHeadersVisible = $false; $tab.SelectionMode = 'FullRowSelect'; $tab.AutoSizeColumnsMode = 'Fill'
    foreach ($c in 'Numero', 'Cliente', 'Data', 'Importo') { [void]$tab.Columns.Add($c, $c) }
    for ($n = 1; $n -le $quante; $n++) { [void]$tab.Rows.Add(("2026/{0:000}" -f $n), $clienti[$n % 7], ("{0:00}/11/2026" -f (1 + $n % 28)), "$($n * 10),50") }
    $tab.Add_SelectionChanged({ if ($tab.SelectedRows.Count) { Segna 'scelta' @{ v = [string]$tab.SelectedRows[0].Cells[0].Value } } })
}
$tab.Dock = 'Fill'
$esporta.Add_Click({
    Segna 'esporta' @{ v = 1 }
    $s = New-Object Windows.Forms.SaveFileDialog; $s.Filter = 'Elenco (*.csv)|*.csv|Tutti i file (*.*)|*.*'; $s.FileName = 'elenco'; $s.InitialDirectory = [Environment]::GetFolderPath('MyDocuments')
    if ($s.ShowDialog($f) -eq 'OK') { [IO.File]::WriteAllText($s.FileName, "Numero;Cliente`r`n2026/001;Trasporti Lazzari`r`n"); Segna 'salvato' @{ v = $s.FileName } } else { Segna 'annullato' @{ v = 1 } }
})
$f.Controls.Add($tab); $f.Controls.Add($alto); $f.Controls.Add($menu); $tab.BringToFront()
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
