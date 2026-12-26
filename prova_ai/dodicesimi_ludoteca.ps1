# Il catalogo di una ludoteca: elenco dei giochi, ricerca per titolo, scheda nuova, scheda da correggere, elimina. Jack non l'ha mai visto. Solo ASCII.
# Scrive in un file quello che succede DAVVERO: a giudicare e' lui, non Jack. Un titolo uguale a uno che c'e' gia' lo accetta senza dire niente, come fanno in tanti.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$ac = [char]0xE0
$nome = 'Catalogo giochi'
# numero, titolo, giocatori da, a, eta', minuti, scaffale, copie, mancano dei pezzi, note (le stesse righe stanno in dodicesimi.py)
$righe = @(
    @(1, 'Il Gatto Sonnambulo', 2, 4, 5, 15, 'A', 1, $false, ''),
    @(2, 'Fantasmi in Soffitta', 2, 6, 8, 45, 'A', 2, $false, ''),
    @(3, 'La Gara delle Lumache', 2, 6, 4, 20, 'A', 1, $false, ''),
    @(4, 'Pirati in Cantina', 2, 4, 7, 30, 'B', 1, $true, 'Manca una moneta'),
    @(5, 'Il Bosco dei Sussurri', 1, 4, 10, 60, 'B', 1, $false, ''),
    @(6, 'Cuochi Pasticcioni', 3, 6, 7, 30, 'B', 2, $false, ''),
    @(7, 'Pirati a merenda', 2, 6, 5, 30, 'B', 1, $false, ''),
    @(8, 'Treni e Capistazione', 2, 5, 8, 75, 'C', 1, $false, ''),
    @(9, 'Il Faro di Capo Vento', 2, 4, 10, 60, 'C', 1, $true, 'Mancano due barche'),
    @(10, 'Parole Storte', 3, 10, 10, 30, 'C', 2, $false, ''),
    @(11, 'Isole di Fuoco', 2, 5, 10, 90, 'C', 1, $false, ''),
    @(12, 'Domino degli Animali', 2, 4, 3, 15, 'A', 1, $false, 'Pezzi grandi, per i piccoli')
)
$giochi = New-Object Collections.ArrayList
foreach ($r in $righe) {
    [void]$giochi.Add(@{ n = $r[0]; titolo = $r[1]; da = $r[2]; fino = $r[3]; eta = $r[4]; durata = $r[5]; scaffale = $r[6]; copie = $r[7]; manca = $r[8]; note = $r[9] })
}
$script:prossimo = 13
$f = New-Object Windows.Forms.Form
$f.Text = 'Ludoteca Verdolini - Catalogo giochi'; $f.Size = New-Object Drawing.Size 960, 620; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 54
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Cerca un titolo'; $e1.SetBounds(12, 16, 112, 24)
$filtro = New-Object Windows.Forms.TextBox; $filtro.SetBounds(128, 13, 240, 28)
$cerca = New-Object Windows.Forms.Button; $cerca.Text = 'Cerca'; $cerca.SetBounds(378, 10, 90, 32)
$tutti = New-Object Windows.Forms.Button; $tutti.Text = 'Mostra tutti'; $tutti.SetBounds(476, 10, 120, 32)
$alto.Controls.AddRange(@($e1, $filtro, $cerca, $tutti))
$elenco = New-Object Windows.Forms.ListView; $elenco.View = 'Details'; $elenco.FullRowSelect = $true; $elenco.GridLines = $true; $elenco.MultiSelect = $false; $elenco.HideSelection = $false; $elenco.Dock = 'Fill'
$colonne = @('N.', 'Titolo', 'Giocatori', "Et$ac", 'Durata', 'Scaffale', 'Copie', 'Stato')
$larghezze = @(50, 280, 95, 70, 90, 100, 70, 130)
for ($i = 0; $i -lt $colonne.Count; $i++) { [void]$elenco.Columns.Add($colonne[$i], $larghezze[$i]) }
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$nuovo = New-Object Windows.Forms.Button; $nuovo.Text = 'Nuovo gioco...'; $nuovo.SetBounds(12, 10, 150, 36)
$apri = New-Object Windows.Forms.Button; $apri.Text = 'Apri scheda...'; $apri.SetBounds(172, 10, 150, 36)
$elimina = New-Object Windows.Forms.Button; $elimina.Text = 'Elimina'; $elimina.SetBounds(332, 10, 110, 36)
$quanti = New-Object Windows.Forms.Label; $quanti.SetBounds(470, 18, 300, 24)
$basso.Controls.AddRange(@($nuovo, $apri, $elimina, $quanti))
function Riempi($t) {
    $elenco.Items.Clear()
    foreach ($g in $giochi) {
        if (-not $t -or $g.titolo -like "*$t*") {
            $chi = if ($g.da -eq $g.fino) { "$($g.da)" } else { "$($g.da) - $($g.fino)" }
            $come = if ($g.manca) { 'Incompleto' } else { 'Completo' }
            $testi = [string[]]@("$($g.n)", $g.titolo, $chi, "$($g.eta)+", "$($g.durata) min", $g.scaffale, "$($g.copie)", $come)
            $v = New-Object Windows.Forms.ListViewItem (, $testi)
            $v.Tag = $g; [void]$elenco.Items.Add($v)
        }
    }
    $quanti.Text = "$($elenco.Items.Count) giochi in elenco"
}
function Numero($minimo, $massimo, $valore) {
    $n = New-Object Windows.Forms.NumericUpDown; $n.Minimum = $minimo; $n.Maximum = $massimo; $n.Value = $valore
    return $n
}
function Scheda($g) {
    $d = New-Object Windows.Forms.Form
    $d.Text = $(if ($g) { "Scheda n. $($g.n)" } else { 'Nuovo gioco' }); $d.ClientSize = New-Object Drawing.Size 500, 442; $d.StartPosition = 'CenterParent'
    $d.FormBorderStyle = 'FixedDialog'; $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.Font = $f.Font
    $c = $(if ($g) { $g } else { @{ titolo = ''; da = 1; fino = 1; eta = 0; durata = 0; scaffale = ''; copie = 1; manca = $false; note = '' } })
    $titolo = New-Object Windows.Forms.TextBox; $titolo.Text = $c.titolo
    $da = Numero 1 20 $c.da
    $fino = Numero 1 20 $c.fino
    $eta = Numero 0 18 $c.eta
    $durata = Numero 0 600 $c.durata
    $scaffale = New-Object Windows.Forms.ComboBox; $scaffale.DropDownStyle = 'DropDownList'
    foreach ($s in 'A', 'B', 'C', 'D', 'Magazzino') { [void]$scaffale.Items.Add($s) }
    if ($c.scaffale) { $scaffale.SelectedItem = $c.scaffale }
    $copie = Numero 1 50 $c.copie
    $campi = @(@('Titolo', $titolo, 290), @('Giocatori, minimo', $da, 90), @('Giocatori, massimo', $fino, 90), @("Et$ac minima (anni)", $eta, 90), @('Durata (minuti)', $durata, 90), @('Scaffale', $scaffale, 150), @('Copie', $copie, 90))
    $y = 18
    foreach ($q in $campi) {
        $e = New-Object Windows.Forms.Label; $e.Text = $q[0]; $e.SetBounds(20, ($y + 3), 155, 24); $d.Controls.Add($e)
        $q[1].SetBounds(180, $y, $q[2], 28); $d.Controls.Add($q[1]); $y += 38
    }
    $manca = New-Object Windows.Forms.CheckBox; $manca.Text = 'Mancano dei pezzi'; $manca.Checked = $c.manca; $manca.SetBounds(180, $y, 290, 28); $d.Controls.Add($manca); $y += 38
    $e = New-Object Windows.Forms.Label; $e.Text = 'Note'; $e.SetBounds(20, ($y + 3), 155, 24); $d.Controls.Add($e)
    $note = New-Object Windows.Forms.TextBox; $note.Text = $c.note; $note.SetBounds(180, $y, 290, 28); $d.Controls.Add($note)
    $salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva'; $salva.SetBounds(250, 390, 105, 36)
    $lascia = New-Object Windows.Forms.Button; $lascia.Text = 'Annulla'; $lascia.SetBounds(365, 390, 105, 36); $lascia.Add_Click({ $d.Close() })
    $salva.Add_Click({
        if (-not $titolo.Text.Trim()) { [void][Windows.Forms.MessageBox]::Show($d, 'Manca il titolo.', $nome, 'OK', 'Warning'); return }
        if (-not $scaffale.SelectedItem) { [void][Windows.Forms.MessageBox]::Show($d, 'Scegli lo scaffale.', $nome, 'OK', 'Warning'); return }
        if ($fino.Value -lt $da.Value) { [void][Windows.Forms.MessageBox]::Show($d, 'I giocatori non tornano: il massimo viene prima del minimo.', $nome, 'OK', 'Warning'); return }
        $s = $(if ($g) { $g } else { @{ n = $script:prossimo } })
        $s.titolo = $titolo.Text.Trim(); $s.da = [int]$da.Value; $s.fino = [int]$fino.Value; $s.eta = [int]$eta.Value; $s.durata = [int]$durata.Value
        $s.scaffale = "$($scaffale.SelectedItem)"; $s.copie = [int]$copie.Value; $s.manca = [bool]$manca.Checked; $s.note = $note.Text.Trim()
        if ($g) { Segna 'modificato' $s } else { [void]$giochi.Add($s); $script:prossimo++; Segna 'nuovo' $s }
        Riempi $filtro.Text.Trim()
        [void][Windows.Forms.MessageBox]::Show($d, "Scheda n. $($s.n) salvata.", $nome, 'OK', 'Information'); $d.Close()
    })
    $d.Controls.AddRange(@($salva, $lascia))
    [void]$d.ShowDialog($f)
}
function ApriScelta {
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un gioco.', $nome, 'OK', 'Warning'); return }
    Scheda $elenco.SelectedItems[0].Tag
}
$cerca.Add_Click({ Riempi $filtro.Text.Trim() })
$filtro.Add_KeyDown({ if ($_.KeyCode -eq 'Return') { $_.SuppressKeyPress = $true; Riempi $filtro.Text.Trim() } })
$tutti.Add_Click({ $filtro.Text = ''; Riempi '' })
$nuovo.Add_Click({ Scheda $null })
$apri.Add_Click({ ApriScelta })
$elenco.Add_DoubleClick({ ApriScelta })
$elimina.Add_Click({
    if (-not $elenco.SelectedItems.Count) { [void][Windows.Forms.MessageBox]::Show($f, 'Seleziona prima un gioco.', $nome, 'OK', 'Warning'); return }
    $via = $elenco.SelectedItems[0].Tag
    if ([Windows.Forms.MessageBox]::Show($f, "Vuoi eliminare la scheda di $($via.titolo)?", $nome, 'YesNo', 'Question') -eq 'Yes') {
        $giochi.Remove($via); Segna 'eliminato' @{ n = $via.n; titolo = $via.titolo }; Riempi $filtro.Text.Trim()
    }
})
$f.Controls.Add($elenco); $f.Controls.Add($alto); $f.Controls.Add($basso)
Riempi ''
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
