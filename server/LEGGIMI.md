# Jack sul mini PC (ASUS VivoMini UN42)

Il mini PC fa da server di Jack sempre acceso sulla rete di casa.

## Prima volta: serve una tastiera USB

La chiavetta USB è già pronta: contiene l'installatore di Ubuntu Server 26.04,
che installa tutto da solo (`autoinstall.yaml` nella chiavetta). Attenzione:
**cancella il disco del mini PC**.

1. Attacca al mini PC la chiavetta, la tastiera, il cavo di rete e la TV.
2. Accendilo e premi più volte **F8** finché compare il menu di avvio
   (se non compare: riavvia e premi più volte **Esc**; in alternativa **F2**,
   poi in "Boot Override" scegli la chiavetta, quella con "UEFI").
3. Scegli la chiavetta (la voce con **UEFI**). Poi non toccare più niente:
   in 15–25 minuti installa tutto e si riavvia da solo.

A fine installazione il mini PC si chiama `jack-server`, l'utente è `jack`
e si entra solo con la chiave `~/.ssh/jack_minipc` di questo PC (nessuna password).

## Installare Jack (dal PC)

```powershell
powershell -ExecutionPolicy Bypass -File server\pubblica_sul_server.ps1 -Indirizzo 192.168.1.x
```

Copia il file `.env`, installa Python 3.12 e i componenti, e attiva:

- `jack.service`: Jack sempre acceso sulla porta 8000, che riparte da solo;
- `jack-aggiorna.timer`: ogni 30 minuti scarica da GitHub le novità e riavvia Jack.

Con `-CopiaDati` porta sul server anche le chat di `dati_locali\` di questo PC.

Poi Jack si apre da qualsiasi dispositivo sul Wi-Fi di casa:
`http://192.168.1.x:8000` (oppure `http://jack-server.local:8000`).

## Comandi utili (sul mini PC, via `ssh -i ~/.ssh/jack_minipc jack@jack-server.local`)

- stato: `systemctl status jack`
- messaggi: `journalctl -u jack -f`
- riavvio: `sudo systemctl restart jack`
