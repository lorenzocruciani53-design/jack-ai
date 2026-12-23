# Un programma che si disegna tutto da solo, come i giochi e certi gestionali: i pulsanti sono solo figure, e il loro nome non lo dice a nessuno.
param([string]$Titolo, [string]$Colore, [string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$voci = @{ 'Nuova partita' = 60; 'Carica partita' = 140; 'Opzioni' = 220 }
$f = New-Object Windows.Forms.Form
$f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.AutoScaleMode = 'None'
$f.SetBounds([int]$env:FINESTRA_X, [int]$env:FINESTRA_Y, 560, 380); $f.BackColor = [Drawing.Color]::FromArgb(24, 28, 60)
$scrive = New-Object Drawing.Font 'Segoe UI', 18
$f.Add_Paint({
    foreach ($v in $voci.Keys) {
        $_.Graphics.FillRectangle([Drawing.Brushes]::SteelBlue, 120, $voci[$v], 300, 56)
        $_.Graphics.DrawString($v, $scrive, [Drawing.Brushes]::White, 150, $voci[$v] + 10)
    }
})
$f.Add_MouseDown({
    $dove = $_
    $quale = $voci.Keys | Where-Object { $dove.X -ge 120 -and $dove.X -le 420 -and $dove.Y -ge $voci[$_] -and $dove.Y -le $voci[$_] + 56 }
    Segna 'premuto' @{ v = "$quale"; x = $dove.X; y = $dove.Y }
})
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
