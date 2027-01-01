# Il programma di una tipografia: i lavori in corso e le consegne. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$si = 'S' + [char]0xEC
$script:lavori = @(
    @('1041', 'Bar Centrale', 'Volantini A5', '500', '12/01/2027', $si),
    @('1044', 'Ristorante Il Gelso', 'Biglietti da visita', '250', '19/01/2027', 'No'),
    @('1047', 'Scuola Arcobaleno', 'Manifesti 70x100', '40', '08/01/2027', $si),
    @('1052', 'Ristorante Il Gelso', 'Menu plastificati', '30', '22/01/2027', $si),
    @('1055', 'Trattoria del Porto', 'Menu plastificati', '25', '18/01/2027', 'No'),
    @('1058', 'Farmacia Bassi', 'Calendari da banco', '200', '11/01/2027', $si))
$f = New-Object Windows.Forms.Form
$f.Text = 'Tipografia Verdolini - Lavori in corso'; $f.Size = New-Object Drawing.Size 1000, 540; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$g = New-Object Windows.Forms.DataGridView; $g.Dock = 'Fill'; $g.ReadOnly = $true; $g.AllowUserToAddRows = $false; $g.AllowUserToDeleteRows = $false; $g.RowHeadersVisible = $false
$g.SelectionMode = 'FullRowSelect'; $g.MultiSelect = $false; $g.AutoSizeColumnsMode = 'Fill'; $g.BackgroundColor = [Drawing.Color]::White
$nomi = 'Numero', 'Cliente', 'Lavoro', 'Copie', 'Consegna', 'Acconto'
for ($n = 0; $n -lt 6; $n++) { [void]$g.Columns.Add("c$n", $nomi[$n]) }
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$mod = New-Object Windows.Forms.Button; $mod.Text = 'Modifica lavoro'; $mod.SetBounds(12, 10, 170, 36)
$basso.Controls.Add($mod)
function Riempi {
    $g.Rows.Clear()
    foreach ($r in $script:lavori) { [void]$g.Rows.Add([object[]]$r) }
}
function Modifica {
    if (-not $g.CurrentRow) { return }
    $numero = "$($g.CurrentRow.Cells[0].Value)"
    $r = $script:lavori | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Lavoro $numero"; $d.ClientSize = New-Object Drawing.Size 440, 290; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($r[1]) - $($r[2])"; $chi.SetBounds(20, 18, 400, 24)
    $lc = New-Object Windows.Forms.Label; $lc.Text = 'Copie'; $lc.SetBounds(20, 62, 150, 24)
    $copie = New-Object Windows.Forms.TextBox; $copie.Text = $r[3]; $copie.SetBounds(180, 58, 160, 28)
    $ld = New-Object Windows.Forms.Label; $ld.Text = 'Consegna (gg/mm/aaaa)'; $ld.SetBounds(20, 106, 160, 24)
    $data = New-Object Windows.Forms.TextBox; $data.Text = $r[4]; $data.SetBounds(180, 102, 160, 28)
    $acc = New-Object Windows.Forms.CheckBox; $acc.Text = 'Acconto versato'; $acc.SetBounds(20, 148, 220, 28); $acc.Checked = ($r[5] -ne 'No')
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva modifiche'; $ok.SetBounds(130, 226, 160, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(300, 226, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        if ($data.Text.Trim() -notmatch '^\d{1,2}/\d{1,2}/\d{2}(\d{2})?$') { [void][Windows.Forms.MessageBox]::Show($d, 'Scrivi la data come gg/mm/aaaa.', 'Tipografia', 'OK', 'Warning'); return }
        $r[3] = $copie.Text.Trim(); $r[4] = $data.Text.Trim(); $r[5] = $(if ($acc.Checked) { $si } else { 'No' })
        Segna 'salvato' @{ numero = $r[0]; cliente = $r[1]; lavoro = $r[2]; copie = $r[3]; consegna = $r[4]; acconto = $r[5] }
        $d.Close()
    })
    $d.Controls.AddRange(@($chi, $lc, $copie, $ld, $data, $acc, $ok, $no))
    [void]$d.ShowDialog($f)
    Riempi
}
$mod.Add_Click({ Modifica })
$g.Add_CellDoubleClick({ if ($_.RowIndex -ge 0) { Modifica } })
$f.Controls.Add($g); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
