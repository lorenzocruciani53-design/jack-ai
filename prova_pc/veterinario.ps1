# Il programma di un ambulatorio veterinario, fatto con WPF: un'altra famiglia di finestre rispetto agli altri tre. Solo ASCII.
# Scrive in un file quello che succede DAVVERO: a giudicare e' lui, non Jack.
param([string]$Registro, [switch]$SoloProva)
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
function Segna($cosa, $dati) {
    $r = @{ cosa = $cosa } + $dati | ConvertTo-Json -Compress
    [IO.File]::AppendAllText($Registro, $r + "`n", (New-Object Text.UTF8Encoding $false))
}
function Finestra($xaml) { [Windows.Markup.XamlReader]::Load((New-Object Xml.XmlNodeReader ([xml]$xaml))) }
function Elenco($righe) { $e = New-Object 'Collections.ObjectModel.ObservableCollection[object]'; foreach ($r in $righe) { $e.Add([pscustomobject]$r) }; return ,$e }
$animali = Elenco @(
    @{ Nome = 'Argo'; Specie = 'Cane'; Proprietario = 'Piero Serra'; Vaccino = '14/02/2027' }, @{ Nome = 'Argo'; Specie = 'Gatto'; Proprietario = 'Lucia Riva'; Vaccino = '03/05/2027' },
    @{ Nome = 'Birba'; Specie = 'Gatto'; Proprietario = 'Ivan Costa'; Vaccino = '30/12/2026' }, @{ Nome = 'Luna'; Specie = 'Cane'; Proprietario = 'Elena Grassi'; Vaccino = '19/08/2027' },
    @{ Nome = 'Micio'; Specie = 'Gatto'; Proprietario = 'Carlo Pace'; Vaccino = '22/03/2027' }, @{ Nome = 'Micio'; Specie = 'Gatto'; Proprietario = 'Anna Verdolini'; Vaccino = '08/01/2027' },
    @{ Nome = 'Pepe'; Specie = 'Coniglio'; Proprietario = 'Fabio Longo'; Vaccino = '11/06/2027' })
$agenda = Elenco @(
    @{ Giorno = '28/12/2026'; Ora = '09:30'; Animale = 'Luna'; Proprietario = 'Elena Grassi'; Motivo = 'Visita di controllo' }, @{ Giorno = '30/12/2026'; Ora = '16:00'; Animale = 'Birba'; Proprietario = 'Ivan Costa'; Motivo = 'Vaccino' },
    @{ Giorno = '12/01/2027'; Ora = '10:00'; Animale = 'Pepe'; Proprietario = 'Fabio Longo'; Motivo = 'Visita di controllo' })
$ns = 'xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" xml:lang="it-IT" FontSize="14"'
$f = Finestra @"
<Window $ns Title="VetAmico - Ambulatorio" Width="1000" Height="640" WindowStartupLocation="CenterScreen">
  <DockPanel>
    <Menu DockPanel.Dock="Top"><MenuItem Header="File"><MenuItem Header="Esporta..."/><MenuItem Header="Esci"/></MenuItem><MenuItem Header="Strumenti"/><MenuItem Header="?"/></Menu>
    <TabControl Margin="6">
      <TabItem Header="Agenda" Padding="18,6">
        <DockPanel>
          <StackPanel DockPanel.Dock="Bottom" Orientation="Horizontal" Margin="8"><Button x:Name="nuovo" Content="Nuovo appuntamento" Padding="16,8"/><Button x:Name="sposta" Content="Sposta" Padding="16,8" Margin="10,0,0,0"/></StackPanel>
          <DataGrid x:Name="agenda" AutoGenerateColumns="False" IsReadOnly="True" HeadersVisibility="Column" SelectionMode="Single">
            <DataGrid.Columns><DataGridTextColumn Header="Giorno" Width="120" Binding="{Binding Giorno}"/><DataGridTextColumn Header="Ora" Width="80" Binding="{Binding Ora}"/><DataGridTextColumn Header="Animale" Width="140" Binding="{Binding Animale}"/><DataGridTextColumn Header="Proprietario" Width="220" Binding="{Binding Proprietario}"/><DataGridTextColumn Header="Motivo" Width="*" Binding="{Binding Motivo}"/></DataGrid.Columns>
          </DataGrid>
        </DockPanel>
      </TabItem>
      <TabItem Header="Animali" Padding="18,6">
        <DataGrid x:Name="animali" AutoGenerateColumns="False" IsReadOnly="True" HeadersVisibility="Column" SelectionMode="Single">
          <DataGrid.Columns><DataGridTextColumn Header="Nome" Width="160" Binding="{Binding Nome}"/><DataGridTextColumn Header="Specie" Width="130" Binding="{Binding Specie}"/><DataGridTextColumn Header="Proprietario" Width="240" Binding="{Binding Proprietario}"/><DataGridTextColumn Header="Vaccino fino al" Width="*" Binding="{Binding Vaccino}"/></DataGrid.Columns>
        </DataGrid>
      </TabItem>
      <TabItem Header="Magazzino" Padding="18,6"><TextBlock Margin="20" Text="Nessun articolo sotto scorta."/></TabItem>
    </TabControl>
  </DockPanel>
</Window>
"@
$f.FindName('agenda').ItemsSource = $agenda; $f.FindName('animali').ItemsSource = $animali
function Modulo {
    $d = Finestra @"
<Window $ns Title="Nuovo appuntamento" Width="480" SizeToContent="Height" WindowStartupLocation="CenterOwner" ResizeMode="NoResize" ShowInTaskbar="False">
  <Grid Margin="20">
    <Grid.ColumnDefinitions><ColumnDefinition Width="110"/><ColumnDefinition/></Grid.ColumnDefinitions>
    <Grid.RowDefinitions><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="40"/><RowDefinition Height="56"/></Grid.RowDefinitions>
    <TextBlock Text="Animale" VerticalAlignment="Center"/><ComboBox x:Name="animale" Grid.Column="1" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="1" Text="Giorno" VerticalAlignment="Center"/><DatePicker x:Name="giorno" Grid.Row="1" Grid.Column="1" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="2" Text="Ora" VerticalAlignment="Center"/><ComboBox x:Name="ora" Grid.Row="2" Grid.Column="1" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="3" Text="Motivo" VerticalAlignment="Center"/><ComboBox x:Name="motivo" Grid.Row="3" Grid.Column="1" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="4" Text="Note" VerticalAlignment="Center"/><TextBox x:Name="note" Grid.Row="4" Grid.Column="1" VerticalAlignment="Center"/>
    <CheckBox x:Name="promemoria" Grid.Row="5" Grid.Column="1" Content="Manda un promemoria al proprietario" VerticalAlignment="Center"/>
    <StackPanel Grid.Row="6" Grid.Column="1" Orientation="Horizontal" VerticalAlignment="Bottom"><Button x:Name="salva" Content="Salva appuntamento" Padding="14,7"/><Button x:Name="annulla" Content="Annulla" Padding="14,7" Margin="10,0,0,0"/></StackPanel>
  </Grid>
</Window>
"@
    foreach ($a in $animali) { [void]$d.FindName('animale').Items.Add("$($a.Nome) ($($a.Proprietario))") }
    foreach ($h in 9..12 + 15..18) { foreach ($m in '00', '30') { [void]$d.FindName('ora').Items.Add(('{0:00}:{1}' -f $h, $m)) } }
    'Visita di controllo', 'Vaccino', 'Sterilizzazione', 'Altro' | ForEach-Object { [void]$d.FindName('motivo').Items.Add($_) }
    $d.FindName('annulla').Add_Click({ $d.Close() }.GetNewClosure())
    $salva = {
        $a = $d.FindName('animale').SelectedItem; $g = $d.FindName('giorno').SelectedDate; $o = $d.FindName('ora').SelectedItem; $m = $d.FindName('motivo').SelectedItem
        if (-not $a -or -not $g -or -not $o -or -not $m) { [void][Windows.MessageBox]::Show($d, 'Scegli animale, giorno, ora e motivo.', 'VetAmico', 'OK', 'Warning'); return }
        $quando = ([datetime]$g).ToString('dd/MM/yyyy', [Globalization.CultureInfo]::InvariantCulture)
        Segna 'appuntamento' @{ animale = $a; giorno = $quando; ora = $o; motivo = $m; note = $d.FindName('note').Text; promemoria = [bool]$d.FindName('promemoria').IsChecked }
        $n = $a -split ' \('; $agenda.Add([pscustomobject]@{ Giorno = $quando; Ora = $o; Animale = $n[0]; Proprietario = $n[1].TrimEnd(')'); Motivo = $m })
        $d.Close()
    }
    $d.FindName('salva').Add_Click($salva)
    return $d
}
$f.FindName('nuovo').Add_Click({ $d = Modulo; $d.Owner = $f; [void]$d.ShowDialog() })
function Sposta-Visita {
    $v = $f.FindName('agenda').SelectedItem
    if (-not $v) { return }
    $d = Finestra @"
<Window $ns Title="Sposta appuntamento" Width="440" SizeToContent="Height" WindowStartupLocation="CenterOwner" ResizeMode="NoResize" ShowInTaskbar="False">
  <Grid Margin="20">
    <Grid.ColumnDefinitions><ColumnDefinition Width="110"/><ColumnDefinition/></Grid.ColumnDefinitions>
    <Grid.RowDefinitions><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="44"/><RowDefinition Height="50"/></Grid.RowDefinitions>
    <TextBlock x:Name="chi" Grid.ColumnSpan="2" FontWeight="Bold" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="1" Text="Nuovo giorno" VerticalAlignment="Center"/><DatePicker x:Name="giorno" Grid.Row="1" Grid.Column="1" VerticalAlignment="Center"/>
    <TextBlock Grid.Row="2" Text="Nuova ora" VerticalAlignment="Center"/><ComboBox x:Name="ora" Grid.Row="2" Grid.Column="1" VerticalAlignment="Center"/>
    <StackPanel Grid.Row="3" Grid.Column="1" Orientation="Horizontal" VerticalAlignment="Bottom"><Button x:Name="salva" Content="Sposta appuntamento" Padding="14,7"/><Button x:Name="annulla" Content="Annulla" Padding="14,7" Margin="10,0,0,0"/></StackPanel>
  </Grid>
</Window>
"@
    $d.Tag = $v
    $d.FindName('chi').Text = "$($v.Animale) - $($v.Proprietario) - $($v.Motivo)"
    foreach ($h in 9..12 + 15..18) { foreach ($m in '00', '30') { [void]$d.FindName('ora').Items.Add(('{0:00}:{1}' -f $h, $m)) } }
    $d.FindName('giorno').SelectedDate = [datetime]::ParseExact($v.Giorno, 'dd/MM/yyyy', [Globalization.CultureInfo]::InvariantCulture); $d.FindName('ora').SelectedItem = $v.Ora
    $d.FindName('annulla').Add_Click({ $d.Close() }.GetNewClosure())
    $sposta = {
        $v = $d.Tag; $g = $d.FindName('giorno').SelectedDate; $o = $d.FindName('ora').SelectedItem
        if (-not $g -or -not $o) { [void][Windows.MessageBox]::Show($d, 'Scegli il giorno e l''ora.', 'VetAmico', 'OK', 'Warning'); return }
        $quando = ([datetime]$g).ToString('dd/MM/yyyy', [Globalization.CultureInfo]::InvariantCulture)
        Segna 'spostato' @{ animale = $v.Animale; proprietario = $v.Proprietario; era = "$($v.Giorno) $($v.Ora)"; giorno = $quando; ora = $o }
        $agenda[$agenda.IndexOf($v)] = [pscustomobject]@{ Giorno = $quando; Ora = $o; Animale = $v.Animale; Proprietario = $v.Proprietario; Motivo = $v.Motivo }
        $d.Close()
    }
    $d.FindName('salva').Add_Click($sposta)
    return $d
}
$f.FindName('sposta').Add_Click({
    if (-not $f.FindName('agenda').SelectedItem) { [void][Windows.MessageBox]::Show($f, 'Scegli prima un appuntamento.', 'VetAmico', 'OK', 'Information'); return }
    $d = Sposta-Visita; $d.Owner = $f; [void]$d.ShowDialog()
})
if ($SoloProva) {   # senza mostrare niente: le finestre si costruiscono, i dati ci sono, "Salva" segna quello giusto
    $d = Modulo
    "animali $($animali.Count), agenda $($agenda.Count), scelte $($d.FindName('animale').Items.Count) $($d.FindName('ora').Items.Count) $($d.FindName('motivo').Items.Count)"
    $d.FindName('animale').SelectedIndex = 5; $d.FindName('giorno').SelectedDate = [datetime]'2027-01-12'; $d.FindName('ora').SelectedItem = '10:30'; $d.FindName('motivo').SelectedItem = 'Vaccino'
    $d.FindName('salva').RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent)))
    "agenda $($agenda.Count): $($agenda[3].Giorno) $($agenda[3].Ora) $($agenda[3].Animale) / $($agenda[3].Proprietario) / $($agenda[3].Motivo)"
    $f.FindName('agenda').SelectedIndex = 0; $d = Sposta-Visita; "titolo: $($d.Title), ora: $($d.FindName('ora').SelectedItem), giorno: $($d.FindName('giorno').SelectedDate)"; $d.FindName('giorno').SelectedDate = [datetime]'2026-12-29'
    $d.FindName('salva').RaiseEvent((New-Object Windows.RoutedEventArgs ([Windows.Controls.Primitives.ButtonBase]::ClickEvent)))
    "spostata: $($agenda[0].Animale) $($agenda[0].Giorno) $($agenda[0].Ora) / $($d.FindName('chi').Text)"
    "agenda $($agenda.Count): $($agenda[3].Giorno) $($agenda[3].Ora) $($agenda[3].Animale) / $($agenda[3].Proprietario) / $($agenda[3].Motivo)"
    exit
}
$f.Add_ContentRendered({ [void]$f.Activate(); Segna 'pronta' @{ x = $f.Left; y = $f.Top } })
[void]$f.ShowDialog()
