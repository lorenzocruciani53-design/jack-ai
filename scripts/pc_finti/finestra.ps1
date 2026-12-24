# La finestra di prova su Windows: scrive in un file tutto quello che le succede DAVVERO (non quello che dice Jack).
param([string]$Titolo, [string]$Colore, [string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$script:clic = 0; $X = [int]$env:FINESTRA_X; $Y = [int]$env:FINESTRA_Y  # come argomenti i numeri negativi non passano
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$f = New-Object Windows.Forms.Form
$f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.AutoScaleMode = 'None'
$f.SetBounds($X, $Y, 620, 480); $f.BackColor = 'White'
$campo = New-Object Windows.Forms.TextBox
$campo.SetBounds(20, 20, 380, 60); $campo.Multiline = $true; $campo.AccessibleName = 'Nome'
$campo.Add_TextChanged({ Segna 'testo' @{ v = $campo.Text } })
$b = New-Object Windows.Forms.Button
$b.Text = if ($env:PULSANTE) { $env:PULSANTE } else { 'Conta' }; $b.SetBounds(430, 20, 140, 50)
$b.Add_Click({ $script:clic++; Segna 'conta' @{ v = $script:clic } })
$tela = New-Object Windows.Forms.Panel
$tela.SetBounds(20, 100, 380, 160); $tela.BackColor = [Drawing.ColorTranslator]::FromHtml($Colore)
$tela.Add_MouseDown({ Segna 'giu' @{ x = $_.X; y = $_.Y; t = "$($_.Button)"; n = $_.Clicks } })
$tela.Add_MouseUp({ Segna 'su' @{ x = $_.X; y = $_.Y } })
$lista = New-Object Windows.Forms.ListBox
$lista.SetBounds(430, 100, 140, 160); 1..200 | ForEach-Object { [void]$lista.Items.Add("riga $_") }
$t = New-Object Windows.Forms.Timer; $t.Interval = 100; $script:cima = 0
$t.Add_Tick({ if ($lista.TopIndex -ne $script:cima) { $script:cima = $lista.TopIndex; Segna 'scorso' @{ v = $script:cima } } })
$t.Start()
$f.Controls.AddRange(@($campo, $b, $tela, $lista))
if ($env:SEGRETA) {  # un campo password (guardia.py)
    $segreta = New-Object Windows.Forms.TextBox
    $segreta.SetBounds(20, 330, 380, 30); $segreta.UseSystemPasswordChar = $true; $segreta.AccessibleName = 'Password'
    $segreta.Add_TextChanged({ Segna 'segreta' @{ v = $segreta.Text.Length } })
    $f.Controls.Add($segreta)
}
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top; dpi = $f.DeviceDpi } })
[Windows.Forms.Application]::Run($f)
