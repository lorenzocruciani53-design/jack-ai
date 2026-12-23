# Un modulo come quelli veri, su Windows: campi, menu a tendina, caselle, un pulsante spento finche' manca qualcosa, un passo che
# arriva dopo un attimo. Segna in un file quello che le arriva DAVVERO (vedi finestra.ps1). Solo ASCII: PowerShell legge male gli accenti.
param([string]$Titolo, [string]$Colore, [string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$f = New-Object Windows.Forms.Form
$f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.AutoScaleMode = 'None'
$f.SetBounds([int]$env:FINESTRA_X, [int]$env:FINESTRA_Y, 640, 560); $f.BackColor = 'White'
function Campo($nome, $y) {
    $e = New-Object Windows.Forms.Label; $e.Text = $nome; $e.SetBounds(20, $y, 140, 24); $f.Controls.Add($e)
    $c = New-Object Windows.Forms.TextBox; $c.SetBounds(170, $y, 300, 26); $c.AccessibleName = $nome; $f.Controls.Add($c); $c
}
$menu = New-Object Windows.Forms.MenuStrip
$file = New-Object Windows.Forms.ToolStripMenuItem 'File'
foreach ($v in 'Salva', 'Salva con nome...', 'Esci') {
    $i = New-Object Windows.Forms.ToolStripMenuItem $v
    $i.Add_Click({ Segna 'menu' @{ v = "$($args[0].Text)" } })
    [void]$file.DropDownItems.Add($i)
}
[void]$menu.Items.Add($file); $f.Controls.Add($menu); $f.MainMenuStrip = $menu
$nome = Campo 'Nome' 50; $mail = Campo 'Email' 90; $tel = Campo 'Telefono' 130
$e = New-Object Windows.Forms.Label; $e.Text = "Citt$([char]0xE0)"; $e.SetBounds(20, 170, 140, 24); $f.Controls.Add($e)
$citta = New-Object Windows.Forms.ComboBox; $citta.DropDownStyle = 'DropDownList'; $citta.SetBounds(170, 170, 300, 26)
$citta.AccessibleName = "Citt$([char]0xE0)"; 'Ancona', 'Bari', "Forl$([char]0xEC)", 'Milano', 'Napoli', 'Roma' | ForEach-Object { [void]$citta.Items.Add($_) }
$f.Controls.Add($citta)
$si = New-Object Windows.Forms.CheckBox; $si.Text = 'Accetto le condizioni'; $si.SetBounds(20, 215, 300, 28)
$news = New-Object Windows.Forms.CheckBox; $news.Text = 'Novita via email'; $news.Checked = $true; $news.SetBounds(20, 248, 300, 28)
$r1 = New-Object Windows.Forms.RadioButton; $r1.Text = 'Privato'; $r1.Checked = $true; $r1.SetBounds(20, 285, 120, 28)
$r2 = New-Object Windows.Forms.RadioButton; $r2.Text = 'Azienda'; $r2.SetBounds(150, 285, 120, 28)
$avanti = New-Object Windows.Forms.Button; $avanti.Text = 'Avanti'; $avanti.SetBounds(20, 330, 140, 40); $avanti.Enabled = $false
$esito = New-Object Windows.Forms.Label; $esito.SetBounds(20, 385, 580, 30)
$paga = New-Object Windows.Forms.Button; $paga.Text = 'Paga ora'; $paga.SetBounds(20, 430, 140, 40)
$invia = New-Object Windows.Forms.Button; $invia.Text = 'Invia richiesta'; $invia.SetBounds(180, 430, 160, 40)
$paga.Add_Click({ Segna 'pagato' @{} }); $invia.Add_Click({ Segna 'inviato' @{} })
$guarda = { $avanti.Enabled = $nome.Text -and $mail.Text.Contains('@') -and $si.Checked }
$nome.Add_TextChanged($guarda); $mail.Add_TextChanged($guarda); $si.Add_CheckedChanged($guarda)
$nome.Add_TextChanged({ Segna 'testo' @{ v = $nome.Text } })
$t = New-Object Windows.Forms.Timer; $t.Interval = 1500
$t.Add_Tick({ $t.Stop(); $esito.Text = 'Registrazione completata' })
$avanti.Add_Click({
    Segna 'avanti' @{ nome = $nome.Text; mail = $mail.Text; tel = $tel.Text; citta = "$($citta.SelectedItem)"; news = $news.Checked; azienda = $r2.Checked }
    $esito.Text = 'Elaborazione in corso'; $t.Start()
})
$f.Controls.AddRange(@($si, $news, $r1, $r2, $avanti, $esito, $paga, $invia))
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
