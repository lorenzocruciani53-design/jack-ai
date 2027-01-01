# Il quaderno di campagna di un'azienda agricola: ogni lavoro nei campi e' una riga. Solo ASCII.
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
$a = [char]0xE0
$titolo = 'Quaderno di campagna'
$script:righe = New-Object Collections.ArrayList
foreach ($r in @(
        @('1', '07/09/2026', 'Vigna piccola', 'Raccolta', 'uva bianca', '1850', 'Aldo'),
        @('2', '15/09/2026', 'Vigna grande', 'Raccolta', 'uva nera', '3200', 'Piero'),
        @('3', '18/09/2026', 'Orto', 'Semina', 'spinaci', '2', 'Samira'),
        @('4', '24/09/2026', 'Frutteto', 'Raccolta', 'mele', '940', 'Aldo'),
        @('5', '02/10/2026', 'Orto', 'Concimazione', 'letame', '300', 'Samira'),
        @('6', '09/10/2026', 'Vigna piccola', 'Trattamento', 'zolfo', '3', 'Piero'),
        @('7', '16/10/2026', 'Frutteto', 'Raccolta', 'mele cotogne', '120', 'Samira'),
        @('8', '27/10/2026', 'Oliveto', 'Raccolta', 'olive', '610', 'Aldo'))) { [void]$script:righe.Add($r) }
$script:ultimo = 8
$f = New-Object Windows.Forms.Form
$f.Text = 'Quaderno di campagna - Azienda agricola Verdolini'; $f.Size = New-Object Drawing.Size 1000, 670; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$nuovo = New-Object Windows.Forms.GroupBox; $nuovo.Text = 'Nuovo lavoro'; $nuovo.Dock = 'Top'; $nuovo.Height = 172
function Campo($testo, $cosa, $x, $y, $largo) {
    $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds($x, $y, $largo, 22); $nuovo.Controls.Add($e)
    $cosa.SetBounds($x, ($y + 24), $largo, 28); $nuovo.Controls.Add($cosa)
}
function Tendina($voci) {
    $t = New-Object Windows.Forms.ComboBox; $t.DropDownStyle = 'DropDownList'
    foreach ($v in $voci) { [void]$t.Items.Add($v) }
    return $t
}
$data = New-Object Windows.Forms.DateTimePicker; $data.Format = 'Custom'; $data.CustomFormat = 'dd/MM/yyyy'; $data.Value = New-Object DateTime 2026, 12, 1
$dove = Tendina @('Frutteto', 'Oliveto', 'Orto', 'Vigna grande', 'Vigna piccola')
$lavoro = Tendina @('Concimazione', 'Irrigazione', 'Potatura', 'Raccolta', 'Semina', 'Trattamento')
$prodotto = New-Object Windows.Forms.TextBox
$quanto = New-Object Windows.Forms.TextBox
$chi = Tendina @('Aldo', 'Piero', 'Samira')
Campo 'Data' $data 16 26 150
Campo 'Appezzamento' $dove 186 26 220
Campo 'Lavoro' $lavoro 426 26 220
Campo 'Prodotto' $prodotto 16 94 390
Campo "Quantit$a (kg)" $quanto 426 94 110
Campo 'Fatto da' $chi 556 94 160
$aggiungi = New-Object Windows.Forms.Button; $aggiungi.Text = 'Aggiungi al quaderno'; $aggiungi.SetBounds(738, 114, 220, 36); $nuovo.Controls.Add($aggiungi)
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
$colonne = @('N.', 'Data', 'Appezzamento', 'Lavoro', 'Prodotto', 'Kg', 'Fatto da'); $larghezze = @(50, 110, 160, 150, 260, 90, 120)
for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$elenco.Columns.Add($colonne[$n], $larghezze[$n]) }
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 54
$elimina = New-Object Windows.Forms.Button; $elimina.Text = 'Elimina la riga'; $elimina.SetBounds(12, 9, 160, 36)
$stato = New-Object Windows.Forms.Label; $stato.SetBounds(190, 17, 700, 24); $stato.Text = ''
$basso.Controls.AddRange(@($elimina, $stato))
function Mostra {
    $elenco.Items.Clear()
    foreach ($r in $script:righe) { [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
    if ($elenco.Items.Count) { $elenco.EnsureVisible($elenco.Items.Count - 1) }
}
$aggiungi.Add_Click({
    $manca = @()
    if ($dove.SelectedIndex -lt 0) { $manca += 'appezzamento' }
    if ($lavoro.SelectedIndex -lt 0) { $manca += 'lavoro' }
    if (-not $prodotto.Text.Trim()) { $manca += 'prodotto' }
    if ($quanto.Text.Trim() -notmatch '^\d+([.,]\d+)?$') { $manca += "quantit$a (solo il numero dei kg)" }
    if ($chi.SelectedIndex -lt 0) { $manca += "chi l'ha fatto" }
    if ($manca.Count) { [void][Windows.Forms.MessageBox]::Show($f, "Da sistemare: $($manca -join ', ').", $titolo, 'OK', 'Warning'); return }
    $script:ultimo++
    $r = @("$($script:ultimo)", $data.Value.ToString('dd/MM/yyyy'), "$($dove.SelectedItem)", "$($lavoro.SelectedItem)", $prodotto.Text.Trim(), $quanto.Text.Trim(), "$($chi.SelectedItem)")
    [void]$script:righe.Add($r)
    Segna 'lavoro' @{ n = $script:ultimo; data = $data.Value.ToString('yyyy-MM-dd'); dove = $r[2]; lavoro = $r[3]; prodotto = $r[4]; kg = $r[5]; chi = $r[6] }
    Mostra
    $dove.SelectedIndex = -1; $lavoro.SelectedIndex = -1; $prodotto.Text = ''; $quanto.Text = ''; $chi.SelectedIndex = -1
    $stato.Text = "Riga $($script:ultimo) aggiunta."
})
$elimina.Add_Click({
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima una riga.', $titolo, 'OK', 'Warning'); return }
    $quale = $elenco.SelectedItems[0].Text
    if ([Windows.Forms.MessageBox]::Show($f, "Vuoi eliminare la riga $($quale)?", $titolo, 'YesNo', 'Question') -ne 'Yes') { return }
    for ($n = $script:righe.Count - 1; $n -ge 0; $n--) { if ($script:righe[$n][0] -eq $quale) { $script:righe.RemoveAt($n) } }
    Segna 'tolto' @{ n = [int]$quale }
    Mostra
    $stato.Text = "Riga $($quale) eliminata."
})
$f.Controls.Add($elenco); $f.Controls.Add($nuovo); $f.Controls.Add($basso)
Mostra
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
