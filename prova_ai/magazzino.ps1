# Un programma vecchio che si disegna tutto da solo: pulsanti e campi sono figure, e il loro nome non lo dice a nessuno. Solo ASCII.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$voci = [ordered]@{ 'Registra carico' = @(40, 250, 210, 48); 'Registra scarico' = @(270, 250, 210, 48); 'Stampa etichetta' = @(500, 250, 210, 48); 'Esci' = @(500, 400, 210, 48) }
$campi = [ordered]@{ 'Codice articolo' = 90; 'Quantita' = 140; 'Scaffale' = 190 }
$script:dentro = @{ 'Codice articolo' = ''; 'Quantita' = ''; 'Scaffale' = '' }
$script:preso = ''; $script:detto = 'Pronto'
$f = New-Object Windows.Forms.Form
$f.Text = 'Magazzino 3.1'; $f.StartPosition = 'CenterScreen'; $f.AutoScaleMode = 'None'; $f.KeyPreview = $true; $f.ClientSize = New-Object Drawing.Size 760, 480
$f.BackColor = [Drawing.Color]::FromArgb(212, 208, 200)
$grande = New-Object Drawing.Font 'Tahoma', 16, ([Drawing.FontStyle]::Bold)
$media = New-Object Drawing.Font 'Tahoma', 12
$f.Add_Paint({
    $g = $_.Graphics
    $g.FillRectangle([Drawing.Brushes]::Navy, 0, 0, 760, 56); $g.DrawString('MAGAZZINO - CARICO E SCARICO', $grande, [Drawing.Brushes]::White, 30, 14)
    foreach ($v in $voci.Keys) {
        $q = $voci[$v]; $g.FillRectangle([Drawing.Brushes]::Gainsboro, $q[0], $q[1], $q[2], $q[3]); $g.DrawRectangle([Drawing.Pens]::DimGray, $q[0], $q[1], $q[2], $q[3])
        $g.DrawString($v, $media, [Drawing.Brushes]::Black, ($q[0] + 28), ($q[1] + 13))
    }
    foreach ($v in $campi.Keys) {
        $b = $campi[$v]
        $g.DrawString($v, $media, [Drawing.Brushes]::Black, 40, ($b + 5)); $g.FillRectangle([Drawing.Brushes]::White, 220, $b, 320, 32); $g.DrawRectangle([Drawing.Pens]::Gray, 220, $b, 320, 32)
        $g.DrawString($script:dentro[$v], $media, [Drawing.Brushes]::Black, 226, ($b + 5))
        if ($script:preso -eq $v) {
            $fine = 230 + $(if ($script:dentro[$v]) { $g.MeasureString($script:dentro[$v], $media).Width } else { 0 })
            $g.DrawLine([Drawing.Pens]::Black, [single]$fine, [single]($b + 5), [single]$fine, [single]($b + 27))
        }
    }
    $g.DrawString($script:detto, $media, [Drawing.Brushes]::DarkGreen, 40, 330)
})
$f.Add_MouseDown({
    $dove = $_
    $script:preso = "$($campi.Keys | Where-Object { $dove.X -ge 220 -and $dove.X -le 540 -and $dove.Y -ge $campi[$_] -and $dove.Y -le $campi[$_] + 32 })"
    $quale = "$($voci.Keys | Where-Object { $q = $voci[$_]; $dove.X -ge $q[0] -and $dove.X -le $q[0] + $q[2] -and $dove.Y -ge $q[1] -and $dove.Y -le $q[1] + $q[3] })"
    if ($quale -like 'Registra*') {
        if ($script:dentro['Codice articolo'] -and $script:dentro['Quantita']) {
            Segna 'registrato' @{ quale = $quale; codice = $script:dentro['Codice articolo']; quanti = $script:dentro['Quantita']; scaffale = $script:dentro['Scaffale'] }
            $script:detto = "$(($quale -split ' ')[1]) registrato: $($script:dentro['Quantita']) x $($script:dentro['Codice articolo'])"
            foreach ($k in @($script:dentro.Keys)) { $script:dentro[$k] = '' }
        } else { $script:detto = 'Manca il codice o la quantita' }
    } elseif ($quale) { Segna 'premuto' @{ v = $quale } }
    if ($quale -eq 'Esci') { $f.Close() }
    $f.Invalidate()
})
$f.Add_KeyPress({
    $c = $_.KeyChar
    if ([int]$c -eq 9 -and $script:preso) { $k = @($campi.Keys); $script:preso = $k[($k.IndexOf($script:preso) + 1) % $k.Count]; $f.Invalidate(); return }
    if ($script:preso -and ([int]$c -ge 32 -or [int]$c -eq 8)) {
        $ora = $script:dentro[$script:preso]
        $script:dentro[$script:preso] = $(if ([int]$c -eq 8) { $ora.Substring(0, [Math]::Max(0, $ora.Length - 1)) } else { $ora + $c }); $f.Invalidate()
    }
})
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
