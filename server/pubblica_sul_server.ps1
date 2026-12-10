# Installa (o reinstalla) Jack sul mini PC, partendo da questo PC.
# Uso:   powershell -ExecutionPolicy Bypass -File server\pubblica_sul_server.ps1 [-Indirizzo 192.168.1.x] [-CopiaDati]
# Serve la chiave ~/.ssh/jack_minipc, gia' autorizzata sul mini PC (utente "jack").
# -CopiaDati porta sul server anche le chat e i file di dati_locali\ di questo PC.
param(
    [string]$Indirizzo = "jack-server.local",
    [string]$Utente = "jack",
    [switch]$CopiaDati
)
$ErrorActionPreference = "Stop"
$radice = Split-Path -Parent $PSScriptRoot
$chiave = Join-Path $HOME ".ssh\jack_minipc"
$dest = "$Utente@$Indirizzo"
$opz = @("-i", $chiave, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=10")

if (-not (Test-Path $chiave)) { throw "Manca la chiave $chiave" }
if (-not (Test-Path (Join-Path $radice ".env"))) { throw "Manca il file .env di Jack su questo PC" }

Write-Host "Collegamento a $dest..."
& ssh @opz $dest "echo ok" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Il mini PC non risponde su $Indirizzo" }

Write-Host "Copio la configurazione (.env) e lo script di installazione..."
& scp @opz (Join-Path $radice ".env") "${dest}:jack.env"
& scp @opz (Join-Path $PSScriptRoot "installa_server.sh") "${dest}:installa_server.sh"

Write-Host "Installo Jack sul mini PC (la prima volta qualche minuto)..."
& ssh @opz $dest "bash ~/installa_server.sh && rm -f ~/installa_server.sh"
if ($LASTEXITCODE -ne 0) { throw "Installazione non riuscita" }

if ($CopiaDati) {
    $dati = Join-Path $radice "dati_locali"
    if (Test-Path $dati) {
        Write-Host "Copio le chat e i dati locali..."
        & ssh @opz $dest "sudo systemctl stop jack"
        tar -C $radice -cf - dati_locali | & ssh @opz $dest "tar -C /opt/jack -xf -"
        & ssh @opz $dest "sudo systemctl start jack"
    }
}
Write-Host "Fatto: Jack gira sul mini PC, porta 8000."
