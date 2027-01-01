# Le chiamate di una ditta che ripara caldaie: un filtro in alto, l'elenco, e la scheda della chiamata. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
# numero, data, cliente, indirizzo, problema, stato, ore, pezzo, prezzo, garanzia
$script:chiamate = @(
    @('409', '18/11/2026', 'Ines Tozzi', 'via Carducci 12', 'Caldaia in blocco', 'Chiusa', '1', 'scheda elettronica', '0,00', $true),
    @('412', '21/12/2026', 'Ugo Conti', 'via dei Tigli 4', 'Perde acqua sotto', 'Aperta', '', '', '0,00', $false),
    @('415', '28/12/2026', 'Rita Tozzi', 'via dei Glicini 3', 'Non parte', 'Aperta', '', '', '0,00', $false),
    @('418', '30/12/2026', 'Ines Tozzi', 'via Carducci 12', 'Non parte', 'Aperta', '', '', '0,00', $false),
    @('419', '30/12/2026', 'Dario Longo', 'via del Lago 12', 'Fa rumore', 'In attesa del pezzo', '', '', '0,00', $false),
    @('421', '31/12/2026', 'Sara Leone', 'via Carducci 21', 'Termosifoni freddi', 'Aperta', '', '', '0,00', $false),
    @('423', '31/12/2026', 'Elio Riva', 'piazza del Pozzo 2', 'Controllo annuale', 'Aperta', '', '', '0,00', $false))
$f = New-Object Windows.Forms.Form
$f.Text = 'Termoservice Verdolini - Chiamate'; $f.Size = New-Object Drawing.Size 1000, 560; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
$nomi = 'N.', 'Data', 'Cliente', 'Indirizzo', 'Problema', 'Stato'; $larghe = 60, 120, 180, 200, 210, 170
for ($n = 0; $n -lt 6; $n++) { [void]$l.Columns.Add($nomi[$n], $larghe[$n]) }
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 52
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Mostra'; $e1.SetBounds(12, 15, 70, 24)
$filtro = New-Object Windows.Forms.ComboBox; $filtro.DropDownStyle = 'DropDownList'; $filtro.SetBounds(86, 11, 200, 28)
'Tutte', 'Da finire', 'Chiuse' | ForEach-Object { [void]$filtro.Items.Add($_) }
$filtro.SelectedItem = 'Da finire'
$alto.Controls.AddRange(@($e1, $filtro))
function Riempi {
    $l.Items.Clear()
    $quali = "$($filtro.SelectedItem)"
    foreach ($r in $script:chiamate) {
        $chiusa = $r[5] -eq 'Chiusa'
        if ($quali -eq 'Tutte' -or ($quali -eq 'Chiuse' -and $chiusa) -or ($quali -eq 'Da finire' -and -not $chiusa)) {
            [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($r[0], $r[1], $r[2], $r[3], $r[4], $r[5]))))
        }
    }
}
function Etichetta($testo, $y) {
    $e = New-Object Windows.Forms.Label; $e.Text = $testo; $e.SetBounds(20, ($y + 4), 190, 24)
    return $e
}
function Scheda {
    if (-not $l.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima una chiamata.', 'Termoservice', 'OK', 'Warning'); return }
    $numero = $l.SelectedItems[0].Text
    $r = $script:chiamate | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Chiamata $numero"; $d.ClientSize = New-Object Drawing.Size 480, 360; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($r[2]), $($r[3]) - $($r[4])"; $chi.SetBounds(20, 16, 440, 24)
    $stato = New-Object Windows.Forms.ComboBox; $stato.DropDownStyle = 'DropDownList'; $stato.SetBounds(220, 54, 220, 28)
    'Aperta', 'In attesa del pezzo', 'Chiusa' | ForEach-Object { [void]$stato.Items.Add($_) }; $stato.SelectedItem = $r[5]
    $ore = New-Object Windows.Forms.ComboBox; $ore.DropDownStyle = 'DropDownList'; $ore.SetBounds(220, 98, 100, 28)
    '', '0,5', '1', '1,5', '2', '2,5', '3', '4' | ForEach-Object { [void]$ore.Items.Add($_) }; $ore.SelectedItem = $r[6]
    $pezzo = New-Object Windows.Forms.TextBox; $pezzo.Text = $r[7]; $pezzo.SetBounds(220, 142, 220, 28)
    $garanzia = New-Object Windows.Forms.CheckBox; $garanzia.Text = 'Impianto in garanzia'; $garanzia.Checked = $r[9]; $garanzia.SetBounds(220, 184, 220, 28)
    $prezzo = New-Object Windows.Forms.TextBox; $prezzo.Text = $r[8]; $prezzo.SetBounds(220, 226, 100, 28)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(226, 304, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(350, 304, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        if ("$($stato.SelectedItem)" -eq 'Chiusa' -and -not "$($ore.SelectedItem)") {
            [void][Windows.Forms.MessageBox]::Show($d, 'Per chiudere la chiamata servono le ore di lavoro.', 'Termoservice', 'OK', 'Warning'); return
        }
        $r[5] = "$($stato.SelectedItem)"; $r[6] = "$($ore.SelectedItem)"; $r[7] = $pezzo.Text.Trim(); $r[8] = $prezzo.Text.Trim(); $r[9] = [bool]$garanzia.Checked
        Segna 'salvato' @{ numero = $r[0]; cliente = $r[2]; stato = $r[5]; ore = $r[6]; pezzo = $r[7]; prezzo = $r[8]; garanzia = $r[9] }
        $d.Close()
    })
    $d.Controls.AddRange(@($chi, (Etichetta 'Stato' 54), $stato, (Etichetta 'Ore di lavoro' 98), $ore, (Etichetta 'Pezzo cambiato' 142), $pezzo, $garanzia, (Etichetta 'Pezzo da pagare (euro)' 226), $prezzo, $ok, $no))
    [void]$d.ShowDialog($f)
    Riempi
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri chiamata'; $apri.SetBounds(12, 10, 170, 36); $apri.Add_Click({ Scheda })
$basso.Controls.Add($apri)
$filtro.Add_SelectedIndexChanged({ Riempi })
$l.Add_DoubleClick({ Scheda })
$f.Controls.Add($l); $f.Controls.Add($alto); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
