# Il programma di chi amministra un condominio: chi ci abita, le letture dell'acqua, le quote del mese. Solo ASCII.
# Scrive in un file quello che viene registrato DAVVERO: a giudicare e' lui, non chi lo usa.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$aa = [char]0xE0; $ee = [char]0xE8; $uu = [char]0xF9
# interno;nome;piano;telefono;lettura di settembre;lettura di dicembre;quota;mesi pagati
$elenco = @'
1;Moretti Livia;terra;333 5550201;1502;1549;58,00;Ottobre Novembre Dicembre
2;Bassi Carla;terra;333 5550202;1231;;61,50;Ottobre Novembre
3;Conti Sara;primo;333 5550203;1018;1066;64,00;Ottobre Novembre
4;Longo Fabio;primo;333 5550204;846;;64,00;Ottobre Novembre Dicembre
5;Riva Lucia;primo;333 5550205;1078;;59,00;Ottobre Novembre
6;Testa Bruno;secondo;333 5550206;1340;;59,00;Ottobre
7;Fontana Dario;secondo;333 5550207;915;958;66,50;Ottobre Novembre Dicembre
8;Marini Olga;secondo;333 5550208;921;;66,50;Ottobre Novembre
9;Fabbri Paolo;terzo;333 5550209;1402;;62,00;Ottobre Novembre
10;Leone Ivo;terzo;333 5550210;777;803;62,00;Ottobre Novembre Dicembre
11;Conti Paolo;terzo;333 5550211;655;;70,00;Ottobre Novembre
12;Blasi Rita;quarto;333 5550212;1190;1238;72,00;Ottobre Novembre Dicembre
'@
$case = @()
foreach ($r in ($elenco -split "`r?`n")) {
    if (-not $r.Trim()) { continue }
    $x = $r.Trim().Split(';')
    $case += [pscustomobject]@{ interno = [int]$x[0]; nome = $x[1]; piano = $x[2]; telefono = $x[3]; prima = [int]$x[4]; ora = $x[5]; quando = $(if ($x[5]) { '20/12/2026' } else { '' }); stimata = ''; quota = $x[6]; pagati = $x[7] }
}
$f = New-Object Windows.Forms.Form
$f.Text = 'Condominio Facile 5 - Via dei Glicini 14'; $f.Size = New-Object Drawing.Size 960, 640; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
function Avvisa($testo) { [void][Windows.Forms.MessageBox]::Show($f, $testo, 'Condominio Facile', 'OK', 'Warning') }
function Sicuro($testo) { return ([Windows.Forms.MessageBox]::Show($f, $testo, 'Condominio Facile', 'YesNo', 'Question') -eq 'Yes') }
function Tabella($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Condomini'; $p2 = New-Object Windows.Forms.TabPage 'Letture acqua'; $p3 = New-Object Windows.Forms.TabPage 'Quote'
[void]$schede.TabPages.AddRange(@($p1, $p2, $p3))

# --- chi ci abita
$tabC = Tabella @('Interno', 'Nome', 'Piano', 'Telefono') @(90, 280, 160, 220)
foreach ($c in $case) { [void]$tabC.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@("$($c.interno)", $c.nome, $c.piano, $c.telefono)))) }
$p1.Controls.Add($tabC)

# --- le letture dell'acqua
$tabL = Tabella @('Interno', 'Nome', 'Settembre', 'Dicembre', 'Letta il', 'Stimata') @(80, 240, 130, 130, 140, 100)
$su = New-Object Windows.Forms.Panel; $su.Dock = 'Top'; $su.Height = 196
$l1 = New-Object Windows.Forms.Label; $l1.Text = 'Interno'; $l1.SetBounds(16, 19, 150, 24)
$interno = New-Object Windows.Forms.ComboBox; $interno.DropDownStyle = 'DropDownList'; $interno.SetBounds(176, 16, 280, 28)
foreach ($c in $case) { [void]$interno.Items.Add("$($c.interno) - $($c.nome)") }
$l2 = New-Object Windows.Forms.Label; $l2.Text = 'Data della lettura'; $l2.SetBounds(16, 57, 150, 24)
$quando = New-Object Windows.Forms.DateTimePicker; $quando.Format = 'Custom'; $quando.CustomFormat = 'dd/MM/yyyy'; $quando.SetBounds(176, 54, 160, 28)
$l3 = New-Object Windows.Forms.Label; $l3.Text = 'Metri cubi'; $l3.SetBounds(16, 95, 150, 24)
$cubi = New-Object Windows.Forms.TextBox; $cubi.SetBounds(176, 92, 160, 28)
$stimata = New-Object Windows.Forms.CheckBox; $stimata.Text = 'Lettura stimata'; $stimata.SetBounds(356, 92, 200, 28)
$registra = New-Object Windows.Forms.Button; $registra.Text = 'Registra lettura'; $registra.SetBounds(176, 132, 180, 36)
$detto = New-Object Windows.Forms.Label; $detto.Text = ''; $detto.SetBounds(372, 140, 560, 24)
$su.Controls.AddRange(@($l1, $interno, $l2, $quando, $l3, $cubi, $stimata, $registra, $detto))
function RiempiLetture {
    $tabL.Items.Clear()
    foreach ($c in $case) { [void]$tabL.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]@("$($c.interno)", $c.nome, "$($c.prima)", "$($c.ora)", $c.quando, $c.stimata)))) }
}
$registra.Add_Click({
    if ($interno.SelectedIndex -lt 0) { Avvisa "Scegli prima l'interno."; return }
    $t = $cubi.Text.Trim()
    if ($t -notmatch '^\d{1,6}$') { Avvisa "I metri cubi si scrivono solo in cifre, senza punti, virgole o lettere. Per esempio: 1284"; return }
    $c = $case[$interno.SelectedIndex]; $v = [int]$t
    if ($v -lt $c.prima) { Avvisa "La lettura dell'interno $($c.interno) non pu$([char]0xF2) essere pi$uu bassa di quella di settembre ($($c.prima))."; return }
    if ($c.ora -and -not (Sicuro "Per l'interno $($c.interno) c'$ee gi$aa una lettura di dicembre: $($c.ora). Vuoi sostituirla con $($v)?")) { return }
    $c.ora = "$v"; $c.quando = $quando.Value.ToString('dd/MM/yyyy'); $c.stimata = $(if ($stimata.Checked) { 'si' } else { '' })
    Segna 'lettura' @{ interno = $c.interno; nome = $c.nome; valore = $v; data = $quando.Value.ToString('yyyy-MM-dd'); stimata = $stimata.Checked }
    $detto.Text = "Registrata: interno $($c.interno), $v metri cubi, il $($c.quando)"
    $interno.SelectedIndex = -1; $cubi.Text = ''; $stimata.Checked = $false
    RiempiLetture
})
$p2.Controls.Add($tabL); $p2.Controls.Add($su)

# --- le quote del mese
$tabQ = Tabella @('Interno', 'Nome', 'Quota', 'Stato') @(90, 280, 160, 180)
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 52
$l4 = New-Object Windows.Forms.Label; $l4.Text = 'Mese'; $l4.SetBounds(16, 15, 60, 24)
$mese = New-Object Windows.Forms.ComboBox; $mese.DropDownStyle = 'DropDownList'; $mese.SetBounds(80, 12, 180, 28)
'Ottobre', 'Novembre', 'Dicembre' | ForEach-Object { [void]$mese.Items.Add($_) }
$alto.Controls.AddRange(@($l4, $mese))
$basso = New-Object Windows.Forms.Panel; $basso.Dock = 'Bottom'; $basso.Height = 56
$paga = New-Object Windows.Forms.Button; $paga.Text = 'Segna come pagata'; $paga.SetBounds(12, 10, 190, 36)
$togli = New-Object Windows.Forms.Button; $togli.Text = 'Togli il pagamento'; $togli.SetBounds(212, 10, 190, 36)
$basso.Controls.AddRange(@($paga, $togli))
function RiempiQuote {
    $tabQ.Items.Clear(); $m = "$($mese.SelectedItem)"
    foreach ($c in $case) {
        $stato = $(if (($c.pagati -split ' ') -contains $m) { 'Pagata' } else { 'Da pagare' })
        $v = New-Object Windows.Forms.ListViewItem (, [string[]]@("$($c.interno)", $c.nome, "$($c.quota) euro", $stato)); $v.Tag = $c.interno
        [void]$tabQ.Items.Add($v)
    }
}
$mese.Add_SelectedIndexChanged({ RiempiQuote })
$mese.SelectedIndex = 2
$paga.Add_Click({
    if (-not $tabQ.SelectedItems.Count) { Avvisa 'Seleziona prima un condomino.'; return }
    $n = $tabQ.SelectedItems[0].Tag; $c = $case | Where-Object { $_.interno -eq $n }; $m = "$($mese.SelectedItem)"
    if (($c.pagati -split ' ') -contains $m) { Avvisa "La quota di $($m.ToLower()) di $($c.nome) risulta gi$aa pagata."; return }
    if (-not (Sicuro "Segnare come pagata la quota di $($m.ToLower()) di $($c.nome), interno $($c.interno)? Sono $($c.quota) euro.")) { return }
    $c.pagati = "$($c.pagati) $m"
    Segna 'pagata' @{ interno = $c.interno; nome = $c.nome; mese = $m }
    RiempiQuote
})
$togli.Add_Click({
    if (-not $tabQ.SelectedItems.Count) { Avvisa 'Seleziona prima un condomino.'; return }
    $n = $tabQ.SelectedItems[0].Tag; $c = $case | Where-Object { $_.interno -eq $n }; $m = "$($mese.SelectedItem)"
    if (($c.pagati -split ' ') -notcontains $m) { Avvisa "La quota di $($m.ToLower()) di $($c.nome) non risulta pagata."; return }
    if (-not (Sicuro "Togliere il pagamento di $($m.ToLower()) di $($c.nome), interno $($c.interno)?")) { return }
    $c.pagati = (($c.pagati -split ' ') | Where-Object { $_ -ne $m }) -join ' '
    Segna 'tolta' @{ interno = $c.interno; nome = $c.nome; mese = $m }
    RiempiQuote
})
$p3.Controls.Add($tabQ); $p3.Controls.Add($alto); $p3.Controls.Add($basso)

$f.Controls.Add($schede)
RiempiLetture
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
