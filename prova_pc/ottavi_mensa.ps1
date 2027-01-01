# La mensa di una scuola: i bambini con la loro scheda (classe, telefono, dieta), il menu della settimana, le presenze. Solo ASCII.
# Scrive in un file quello che viene salvato DAVVERO: a giudicare e' lui.
param([string]$Registro)
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);'
[void][W.U]::SetProcessDpiAwarenessContext([IntPtr](-4))
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
$i = [char]0xEC
$bambini = @(
    @{ id = 1; nome = 'Amadei Sofia'; classe = '1A'; tel = '333 5550601'; diete = @() },
    @{ id = 2; nome = 'Bassi Leo'; classe = '1A'; tel = '333 5550602'; diete = @('Senza glutine') },
    @{ id = 3; nome = 'Conti Emma'; classe = '1B'; tel = '333 5550603'; diete = @() },
    @{ id = 4; nome = 'Farouk Amina'; classe = '1B'; tel = '333 5550604'; diete = @('Senza maiale') },
    @{ id = 5; nome = 'Galli Pietro'; classe = '2A'; tel = '333 5550605'; diete = @() },
    @{ id = 6; nome = 'Longo Greta'; classe = '2A'; tel = '333 5550606'; diete = @('Senza latte') },
    @{ id = 7; nome = 'Riva Martina'; classe = '2A'; tel = '333 5550607'; diete = @('Senza uova') },
    @{ id = 8; nome = 'Riva Matteo'; classe = '2A'; tel = '333 5550608'; diete = @('Senza uova', 'Senza frutta secca') },
    @{ id = 9; nome = 'Neri Tommaso'; classe = '2B'; tel = '333 5550609'; diete = @() },
    @{ id = 10; nome = 'Rivi Matteo'; classe = '2B'; tel = '333 5550610'; diete = @('Senza uova') },
    @{ id = 11; nome = 'Costa Bianca'; classe = '3A'; tel = '333 5550611'; diete = @('Vegetariana') },
    @{ id = 12; nome = 'Popescu Darius'; classe = '3A'; tel = '333 5550612'; diete = @() },
    @{ id = 13; nome = 'Serra Alice'; classe = '3B'; tel = '333 5550613'; diete = @('Senza glutine', 'Senza latte') },
    @{ id = 14; nome = 'Longo Fabio'; classe = '4A'; tel = '333 5550614'; diete = @() },
    @{ id = 15; nome = 'Riva Matteo'; classe = '4B'; tel = '333 5550615'; diete = @('Senza uova') },
    @{ id = 16; nome = 'Testa Giorgio'; classe = '4B'; tel = '333 5550616'; diete = @() },
    @{ id = 17; nome = 'Mancini Olga'; classe = '5A'; tel = '333 5550617'; diete = @('Senza frutta secca') },
    @{ id = 18; nome = 'Verdi Luca'; classe = '5A'; tel = '333 5550618'; diete = @() })
$classi = @('1A', '1B', '2A', '2B', '3A', '3B', '4A', '4B', '5A')
$script:ora = $null; $script:zitto = $false
$f = New-Object Windows.Forms.Form
$f.Text = 'Mensa scolastica - Cucina centrale'; $f.Size = New-Object Drawing.Size 1000, 650; $f.StartPosition = 'CenterScreen'; $f.Font = New-Object Drawing.Font 'Segoe UI', 10
$schede = New-Object Windows.Forms.TabControl; $schede.Dock = 'Fill'
$p1 = New-Object Windows.Forms.TabPage 'Presenze di oggi'; $p2 = New-Object Windows.Forms.TabPage 'Menu della settimana'; $p3 = New-Object Windows.Forms.TabPage 'Bambini'
[void]$schede.TabPages.AddRange(@($p1, $p2, $p3))
function Elenco($colonne, $larghezze) {
    $l = New-Object Windows.Forms.ListView; $l.View = 'Details'; $l.FullRowSelect = $true; $l.GridLines = $true; $l.MultiSelect = $false; $l.HideSelection = $false; $l.Dock = 'Fill'
    for ($n = 0; $n -lt $colonne.Count; $n++) { [void]$l.Columns.Add($colonne[$n], $larghezze[$n]) }
    return $l
}
# ---- presenze e menu: si guardano e basta
$pres = Elenco @('Classe', 'Iscritti', 'Presenti oggi') @(120, 120, 160)
foreach ($r in @(@('1A', '19', '17'), @('1B', '18', '18'), @('2A', '21', '19'), @('2B', '20', '20'), @('3A', '22', '21'), @('3B', '17', '15'), @('4A', '20', '18'), @('4B', '21', '21'), @('5A', '23', '20'))) {
    [void]$pres.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r)))
}
$p1.Controls.Add($pres)
$menu = Elenco @('Giorno', 'Primo', 'Secondo', 'Contorno') @(130, 260, 260, 220)
foreach ($r in @(@("Luned$i", 'Pasta al pomodoro', 'Frittata', 'Carote'), @("Marted$i", 'Riso e piselli', 'Merluzzo', 'Patate'), @("Mercoled$i", 'Minestra di verdure', 'Pollo', 'Insalata'),
        @("Gioved$i", 'Pasta al pesto', 'Mozzarella', 'Fagiolini'), @("Venerd$i", 'Crema di zucca', 'Polpette', 'Finocchi'))) { [void]$menu.Items.Add((New-Object Windows.Forms.ListViewItem (, [string[]]$r))) }
$p2.Controls.Add($menu)
# ---- i bambini: l'elenco a sinistra, la scheda a destra
$elenco = Elenco @('Cognome e nome', 'Classe', 'Dieta') @(180, 70, 270)
$alto = New-Object Windows.Forms.Panel; $alto.Dock = 'Top'; $alto.Height = 50
$e1 = New-Object Windows.Forms.Label; $e1.Text = 'Mostra la classe'; $e1.SetBounds(12, 14, 130, 24)
$filtro = New-Object Windows.Forms.ComboBox; $filtro.DropDownStyle = 'DropDownList'; $filtro.SetBounds(146, 10, 120, 28)
[void]$filtro.Items.Add('Tutte'); foreach ($c in $classi) { [void]$filtro.Items.Add($c) }
$alto.Controls.AddRange(@($e1, $filtro))
$scheda = New-Object Windows.Forms.GroupBox; $scheda.Text = 'Scheda'; $scheda.Dock = 'Right'; $scheda.Width = 420; $scheda.Enabled = $false
$chi = New-Object Windows.Forms.Label; $chi.Text = 'Scegli un bambino'; $chi.Font = New-Object Drawing.Font 'Segoe UI', 13; $chi.SetBounds(16, 28, 380, 30)
$e2 = New-Object Windows.Forms.Label; $e2.Text = 'Classe'; $e2.SetBounds(16, 74, 130, 24)
$classe = New-Object Windows.Forms.ComboBox; $classe.DropDownStyle = 'DropDownList'; $classe.SetBounds(156, 70, 100, 28); foreach ($c in $classi) { [void]$classe.Items.Add($c) }
$e3 = New-Object Windows.Forms.Label; $e3.Text = 'Telefono di casa'; $e3.SetBounds(16, 114, 130, 24)
$tel = New-Object Windows.Forms.TextBox; $tel.SetBounds(156, 110, 236, 28)
$dieta = New-Object Windows.Forms.GroupBox; $dieta.Text = 'Dieta'; $dieta.SetBounds(16, 154, 384, 150)
$caselle = @(); $n = 0
foreach ($v in 'Senza glutine', 'Senza latte', 'Senza uova', 'Senza frutta secca', 'Senza maiale', 'Vegetariana') {
    $c = New-Object Windows.Forms.CheckBox; $c.Text = $v; $c.SetBounds((16 + 184 * ($n % 2)), (28 + 38 * [Math]::Floor($n / 2)), 176, 28); $dieta.Controls.Add($c); $caselle += $c; $n++
}
$salva = New-Object Windows.Forms.Button; $salva.Text = 'Salva scheda'; $salva.SetBounds(16, 322, 150, 38)
$lascia = New-Object Windows.Forms.Button; $lascia.Text = 'Annulla modifiche'; $lascia.SetBounds(176, 322, 170, 38)
$scheda.Controls.AddRange(@($chi, $e2, $classe, $e3, $tel, $dieta, $salva, $lascia))
$barra = New-Object Windows.Forms.StatusStrip
$stato = New-Object Windows.Forms.ToolStripStatusLabel; [void]$barra.Items.Add($stato)
function Mostra($scelto) {
    $script:zitto = $true
    $elenco.Items.Clear()
    foreach ($b in $bambini) {
        if ($filtro.SelectedIndex -gt 0 -and $b.classe -ne "$($filtro.SelectedItem)") { continue }
        $v = New-Object Windows.Forms.ListViewItem (, [string[]]@($b.nome, $b.classe, ($b.diete -join ', ')))
        $v.Tag = $b.id
        [void]$elenco.Items.Add($v)
        if ($b.id -eq $scelto) { $v.Selected = $true; $v.EnsureVisible() }
    }
    $script:zitto = $false
}
function Carica($b) {
    $script:ora = $b
    $chi.Text = $b.nome; $classe.SelectedItem = $b.classe; $tel.Text = $b.tel
    foreach ($c in $caselle) { $c.Checked = ($b.diete -contains $c.Text) }
    $scheda.Enabled = $true
    $stato.Text = "Scheda di $($b.nome), classe $($b.classe)"
}
$filtro.Add_SelectedIndexChanged({ Mostra 0 })
$elenco.Add_SelectedIndexChanged({
    if ($script:zitto -or -not $elenco.SelectedItems.Count) { return }
    $quale = $elenco.SelectedItems[0].Tag
    foreach ($b in $bambini) { if ($b.id -eq $quale) { Carica $b } }
})
$lascia.Add_Click({ if ($script:ora) { Carica $script:ora; $stato.Text = 'Modifiche annullate.' } })
$salva.Add_Click({
    if (-not $script:ora) { return }
    $b = $script:ora
    $nuove = @($caselle | Where-Object { $_.Checked } | ForEach-Object { $_.Text })
    Segna 'scheda' @{ id = $b.id; nome = $b.nome; classe_prima = $b.classe; classe = "$($classe.SelectedItem)"; tel_prima = $b.tel; tel = $tel.Text.Trim(); diete_prima = ($b.diete -join ', '); diete = ($nuove -join ', ') }
    $b.classe = "$($classe.SelectedItem)"; $b.tel = $tel.Text.Trim(); $b.diete = $nuove
    Mostra $b.id
    $stato.Text = "Scheda di $($b.nome) salvata."
    [void][Windows.Forms.MessageBox]::Show($f, "Scheda di $($b.nome) salvata.", 'Mensa scolastica', 'OK', 'Information')
})
$p3.Controls.Add($elenco); $p3.Controls.Add($alto); $p3.Controls.Add($scheda)
$f.Controls.Add($schede); $f.Controls.Add($barra)
$filtro.SelectedIndex = 0
$f.Add_Shown({ $f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[Windows.Forms.Application]::Run($f)
