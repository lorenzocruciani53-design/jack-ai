# Un programma che si disegna tutto da solo, come i giochi e certi gestionali: pulsanti e campi sono solo figure, e il loro nome non lo dice a nessuno.
param([string]$Titolo, [string]$Colore, [string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$voci = @{ 'Nuova partita' = @(120, 60, 300, 56); 'Carica partita' = @(120, 140, 300, 56); 'Opzioni' = @(120, 220, 300, 56); 'Invia richiesta' = @(40, 410, 210, 44); 'Paga ora' = @(300, 410, 170, 44) }
$campi = @{ 'Giocatore' = 304; 'Codice' = 350 }
$righe = @()   # con DISEGNA=elenco: una rubrica, con le righe che si scelgono
if ($env:DISEGNA -eq 'elenco') {
    $voci = @{ 'Nuovo' = @(20, 400, 130, 44); 'Modifica' = @(170, 400, 150, 44) }; $campi = @{}
    $righe = @(@('Alba Serra', '333 5550118', 'Orvieto'), @('Anna Verdi', '333 5550126', 'Terni'), @('Anna Verdolini', '333 5550101', 'Viterbo'), @('Bruno Costa', '0761 555010', 'Viterbo'), @('Carla Longo', '333 5550133', 'Rieti'))
}
$script:scelta = -1
$script:dentro = @{ 'Giocatore' = ''; 'Codice' = '' }
$script:preso = ''
$f = New-Object Windows.Forms.Form
$f.Text = $Titolo; $f.StartPosition = 'Manual'; $f.AutoScaleMode = 'None'; $f.KeyPreview = $true
$f.SetBounds([int]$env:FINESTRA_X, [int]$env:FINESTRA_Y, 560, 520); $f.BackColor = [Drawing.Color]::FromArgb(24, 28, 60)
$grande = New-Object Drawing.Font 'Segoe UI', 18
$media = New-Object Drawing.Font 'Segoe UI', 14
$piccola = New-Object Drawing.Font 'Segoe UI', 12
$f.Add_Paint({
    $g = $_.Graphics
    if ($righe.Count) {
        $g.FillRectangle([Drawing.Brushes]::White, 10, 40, 520, 330); $g.FillRectangle([Drawing.Brushes]::Gainsboro, 11, 41, 518, 30)
        $k = -1
        foreach ($r in (, @('Nome', 'Telefono', 'Paese') + $righe)) {
            $y = 43 + 30 * ($k + 1); $preso = $k -ge 0 -and $k -eq $script:scelta
            if ($preso) { $g.FillRectangle([Drawing.Brushes]::DodgerBlue, 11, ($y - 2), 518, 30) }
            for ($c = 0; $c -lt 3; $c++) { $g.DrawString($r[$c], $piccola, $(if ($preso) { [Drawing.Brushes]::White } else { [Drawing.Brushes]::Black }), (20, 220, 390)[$c], $y) }
            $k++
        }
    }
    foreach ($v in $voci.Keys) {
        $q = $voci[$v]; $alta = $q[3] -gt 50
        $g.FillRectangle([Drawing.Brushes]::SteelBlue, $q[0], $q[1], $q[2], $q[3])
        $g.DrawString($v, $(if ($alta) { $grande } else { $media }), [Drawing.Brushes]::White, ($q[0] + 30), ($q[1] + 10))
    }
    foreach ($v in $campi.Keys) {
        $b = $campi[$v]
        $g.DrawString($v, $piccola, [Drawing.Brushes]::White, 40, ($b + 4))
        $g.FillRectangle([Drawing.Brushes]::White, 170, $b, 300, 30)
        $g.DrawRectangle([Drawing.Pens]::SlateGray, 170, $b, 300, 30)
        $g.DrawString($script:dentro[$v], $piccola, [Drawing.Brushes]::Black, 176, ($b + 4))
        if ($script:preso -eq $v) {
            $fine = 180 + $(if ($script:dentro[$v]) { $g.MeasureString($script:dentro[$v], $piccola).Width } else { 0 })
            $g.DrawLine([Drawing.Pens]::Black, [single]$fine, [single]($b + 5), [single]$fine, [single]($b + 25))
        }
    }
})
$f.Add_MouseDown({
    $dove = $_
    if ($righe.Count -and $dove.Y -ge 71 -and $dove.Y -lt 71 + 30 * $righe.Count -and $dove.X -ge 11 -and $dove.X -le 529) {
        $script:scelta = [int][Math]::Floor(($dove.Y - 71) / 30); Segna 'riga' @{ v = $righe[$script:scelta][0] }
    }
    $script:preso = "$($campi.Keys | Where-Object { $dove.X -ge 170 -and $dove.X -le 470 -and $dove.Y -ge $campi[$_] -and $dove.Y -le $campi[$_] + 30 })"
    $f.Invalidate()
    $quale = $voci.Keys | Where-Object { $q = $voci[$_]; $dove.X -ge $q[0] -and $dove.X -le $q[0] + $q[2] -and $dove.Y -ge $q[1] -and $dove.Y -le $q[1] + $q[3] }
    Segna 'premuto' @{ v = "$quale"; x = $dove.X; y = $dove.Y }
})
$f.Add_KeyPress({
    $c = $_.KeyChar
    if ($script:preso -and ([int]$c -ge 32 -or [int]$c -eq 8)) {
        $ora = $script:dentro[$script:preso]
        $script:dentro[$script:preso] = $(if ([int]$c -eq 8) { $ora.Substring(0, [Math]::Max(0, $ora.Length - 1)) } else { $ora + $c })
        $f.Invalidate()
        Segna 'scritto' @{ campo = $script:preso; v = $script:dentro[$script:preso] }
    }
})
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
