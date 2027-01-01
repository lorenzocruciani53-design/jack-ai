# Il quaderno di un apiario: le arnie in una tabella e una scheda per ognuna. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$arnie = [ordered]@{
    '1' = @{ posto = 'Fila del noce'; visita = '10/11/2026'; covata = 4; regina = $true; note = '' }
    '2' = @{ posto = 'Fila del noce'; visita = '10/11/2026'; covata = 6; regina = $true; note = '' }
    '3' = @{ posto = 'Fila del noce'; visita = '10/11/2026'; covata = 5; regina = $true; note = '' }
    '4' = @{ posto = 'Muretto'; visita = '22/11/2026'; covata = 3; regina = $false; note = 'da nutrire' }
    '5' = @{ posto = 'Muretto'; visita = '22/11/2026'; covata = 4; regina = $true; note = '' }
    '6' = @{ posto = 'Muretto'; visita = '22/11/2026'; covata = 8; regina = $true; note = 'famiglia forte' }
    '7' = @{ posto = 'Orto'; visita = '22/11/2026'; covata = 5; regina = $false; note = '' }
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Apiario - Quaderno delle arnie'; $f.Size = New-Object Drawing.Size 940, 560; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
$col = @('Arnia', 'Posto', 'Ultima visita', 'Telaini di covata', 'Regina vista', 'Note'); $lar = @(70, 160, 130, 140, 110, 240)
for ($n = 0; $n -lt $col.Count; $n++) { [void]$elenco.Columns.Add($col[$n], $lar[$n]) }
function Riempi {
    $elenco.Items.Clear()
    foreach ($k in $arnie.Keys) {
        $a = $arnie[$k]; $si = 'no'; if ($a.regina) { $si = 'si' }
        [void]$elenco.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@($k, $a.posto, $a.visita, "$($a.covata)", $si, $a.note))))
    }
}
function Scheda {
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un''arnia.', 'Apiario', 'OK', 'Warning'); return }
    $k = $elenco.SelectedItems[0].Text; $a = $arnie[$k]
    $d = New-Object Windows.Forms.Form
    $d.Text = "Scheda arnia $k"; $d.ClientSize = New-Object Drawing.Size 440, 290; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $y = 20
    foreach ($t in 'Data visita', 'Telaini di covata', 'Regina', 'Note') { $l = New-Object Windows.Forms.Label; $l.Text = $t; $l.SetBounds(20, ($y + 3), 140, 24); $d.Controls.Add($l); $y += 46 }
    $visita = New-Object Windows.Forms.TextBox; $visita.SetBounds(170, 20, 180, 28); $visita.Text = $a.visita
    $covata = New-Object Windows.Forms.NumericUpDown; $covata.SetBounds(170, 66, 80, 28); $covata.Maximum = 20; $covata.Value = $a.covata
    $regina = New-Object Windows.Forms.CheckBox; $regina.Text = 'Regina vista'; $regina.SetBounds(170, 112, 200, 28); $regina.Checked = $a.regina
    $note = New-Object Windows.Forms.TextBox; $note.SetBounds(170, 158, 240, 28); $note.Text = $a.note
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(170, 230, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(300, 230, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $a.visita = $visita.Text.Trim(); $a.covata = [int]$covata.Value; $a.regina = $regina.Checked; $a.note = $note.Text.Trim()
        Segna 'salvato' @{ arnia = $k; visita = $a.visita; covata = "$($a.covata)"; regina = $a.regina; note = $a.note }
        Riempi; $d.Close()
    })
    $d.Controls.AddRange(@($visita, $covata, $regina, $note, $ok, $no))
    [void]$d.ShowDialog($f)
}
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri scheda...'; $apri.SetBounds(12, 10, 180, 36); $apri.Add_Click({ Scheda })
$basso.Controls.Add($apri)
$elenco.Add_DoubleClick({ Scheda })
$f.Controls.Add($elenco); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
