# Il programma di un ottico: le buste degli occhiali ordinati. Solo ASCII. Scrive nel registro quello che succede davvero.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$script:buste = @(
    @('311', 'Bruno Ferri', 'Da vista, montatura nera', 'In lavorazione', '333 5550121', ''),
    @('314', 'Carla Fontana', 'Da sole graduati', 'Arrivato', '333 5550122', ''),
    @('318', 'Dario Longo', 'Progressivi', 'In lavorazione', '333 5550123', ''),
    @('322', 'Bianca Ferri', 'Da lettura', 'In lavorazione', '333 5550124', ''),
    @('327', 'Anna Costa', 'Da vista, montatura rossa', 'Consegnato', '333 5550125', ''),
    @('330', 'Fabio Serra', 'Da sole', 'In lavorazione', '333 5550126', ''))
$f = New-Object Windows.Forms.Form
$f.Text = 'Ottica Verdolini - Buste'; $f.Size = New-Object Drawing.Size 960, 560; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
$nomi = 'Busta', 'Cliente', 'Occhiali', 'Stato'; $larghe = 90, 230, 360, 200
for ($n = 0; $n -lt 4; $n++) { [void]$l.Columns.Add($nomi[$n], $larghe[$n]) }
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 52
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Cerca cliente'; $e1.SetBounds(12, 15, 110, 24)
$cerca = New-Object Windows.Forms.TextBox; $cerca.SetBounds(128, 12, 230, 28)
$alto.Controls.AddRange(@($e1, $cerca))
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri scheda'; $apri.SetBounds(12, 10, 160, 36)
$basso.Controls.Add($apri)
function Riempi {
    $l.Items.Clear()
    $t = $cerca.Text.Trim()
    foreach ($r in $script:buste) {
        if (-not $t -or $r[1] -like "*$t*") { [void]$l.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]($r[0], $r[1], $r[2], $r[3])))) }
    }
}
function Scheda {
    if (-not $l.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima una busta.', 'Ottica', 'OK', 'Warning'); return }
    $numero = $l.SelectedItems[0].Text
    $r = $script:buste | Where-Object { $_[0] -eq $numero } | Select-Object -First 1
    $d = New-Object Windows.Forms.Form
    $d.Text = "Scheda busta $numero"; $d.ClientSize = New-Object Drawing.Size 440, 300; $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $chi = New-Object Windows.Forms.Label; $chi.Text = "$($r[1]) - $($r[2])"; $chi.SetBounds(20, 18, 400, 24)
    $ls = New-Object Windows.Forms.Label; $ls.Text = 'Stato'; $ls.SetBounds(20, 62, 100, 24)
    $stato = New-Object Windows.Forms.ComboBox; $stato.DropDownStyle = 'DropDownList'; $stato.SetBounds(130, 58, 200, 28)
    'In lavorazione', 'Arrivato', 'Consegnato' | ForEach-Object { [void]$stato.Items.Add($_) }; $stato.SelectedItem = $r[3]
    $lt = New-Object Windows.Forms.Label; $lt.Text = 'Telefono'; $lt.SetBounds(20, 106, 100, 24)
    $tel = New-Object Windows.Forms.TextBox; $tel.Text = $r[4]; $tel.SetBounds(130, 102, 200, 28)
    $ln = New-Object Windows.Forms.Label; $ln.Text = 'Note'; $ln.SetBounds(20, 150, 100, 24)
    $note = New-Object Windows.Forms.TextBox; $note.Text = $r[5]; $note.Multiline = $true; $note.SetBounds(130, 146, 280, 70)
    $ok = New-Object Windows.Forms.Button; $ok.Text = 'Salva'; $ok.SetBounds(180, 244, 110, 38)
    $no = New-Object Windows.Forms.Button; $no.Text = 'Annulla'; $no.SetBounds(300, 244, 110, 38); $no.Add_Click({ $d.Close() })
    $ok.Add_Click({
        $r[3] = "$($stato.SelectedItem)"; $r[4] = $tel.Text.Trim(); $r[5] = $note.Text.Trim()
        Segna 'salvato' @{ busta = $r[0]; cliente = $r[1]; stato = $r[3]; telefono = $r[4]; note = $r[5] }
        $d.Close()
    })
    $d.Controls.AddRange(@($chi, $ls, $stato, $lt, $tel, $ln, $note, $ok, $no))
    [void]$d.ShowDialog($f)
    Riempi
}
$cerca.Add_TextChanged({ Riempi })
$apri.Add_Click({ Scheda })
$l.Add_DoubleClick({ Scheda })
$f.Controls.Add($l); $f.Controls.Add($alto); $f.Controls.Add($basso)
Riempi
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
