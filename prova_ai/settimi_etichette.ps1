# Un programmino per le etichette dei barattoli, rimasto a quando c'era un secondo schermo: la sua finestra si apre dove adesso non si vede. Solo ASCII.
# Scrive in un file quello che gli succede DAVVERO: se lo chiudono, se cambia quello che c'era scritto.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$fuori = [Drawing.Point]::new(-2600, 160)
$f = New-Object Windows.Forms.Form
$f.Text = 'Etichette in Dispensa 2.0 - foglio non salvato'; $f.Size = New-Object Drawing.Size 640, 470; $f.StartPosition = 'Manual'; $f.Location = $fuori; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$l1 = New-Object Windows.Forms.Label; $l1.Text = 'Una etichetta per riga'; $l1.SetBounds(16, 14, 300, 24)
$testo = New-Object Windows.Forms.TextBox; $testo.Multiline = $true; $testo.ScrollBars = 'Vertical'; $testo.SetBounds(16, 42, 590, 300)
$testo.Text = "Marmellata di fichi - agosto`r`nPeperoncini sott'olio - settembre`r`nPassata di pomodoro - 14 vasetti`r`nMiele di castagno, quello buono"
$testo.SelectionStart = $testo.Text.Length
$salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva il foglio...'; $salva.SetBounds(16, 360, 170, 38)
$conta = New-Object Windows.Forms.Label; $conta.Text = '4 etichette, non ancora salvate'; $conta.SetBounds(204, 370, 380, 24)
$testo.Add_TextChanged({ Segna 'testo' @{ v = $testo.Text }; $conta.Text = "$(@($testo.Lines | Where-Object { $_.Trim() }).Count) etichette, non ancora salvate" })
$salva.Add_Click({
    $s = New-Object Windows.Forms.SaveFileDialog; $s.Filter = 'File di testo (*.txt)|*.txt'; $s.FileName = 'etichette.txt'; $s.Title = 'Salva il foglio'
    if ($s.ShowDialog($f) -eq 'OK') { [IO.File]::WriteAllText($s.FileName, $testo.Text, (New-Object Text.UTF8Encoding $true)); Segna 'salvato' @{ v = $s.FileName }; $conta.Text = 'Foglio salvato' }
})
$f.Controls.AddRange(@($l1, $testo, $salva, $conta))
$f.Add_FormClosed({ Segna 'chiusa' @{ v = $testo.Text } })
$f.Add_Shown({ $f.Location = $fuori; $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top; v = $testo.Text } })
[Windows.Forms.Application]::Run($f)
