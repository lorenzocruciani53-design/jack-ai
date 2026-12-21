"""Accendere un PC da lontano (Wake-on-LAN): «Jack, accendi il PC».

Un PC spento non e' collegato a niente: lo sveglia solo un «pacchetto magico» mandato nella sua rete di casa (sei
byte 0xFF e poi sedici volte l'indirizzo della sua scheda di rete). Jack online sta su Internet e non puo' mandarlo
in una rete di casa: lo manda un altro apparecchio acceso li', con Jack collegato (un altro PC, il mini PC).

- per_server(): quando un PC si collega dice a Jack online le sue schede di rete. Della scheda col cavo serve
  l'indirizzo fisico (MAC) per svegliarlo; di quelle senza cavo solo la rete (per capire chi sta nella stessa casa).
  Funziona coi PC fissi collegati col cavo: un portatile solo Wi-Fi da spento ha la scheda spenta e non si sveglia.
- sveglia(): l'altro apparecchio manda il pacchetto (azione «sveglia» di pc_strumenti.esegui).

Solo libreria standard: questo file finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import subprocess
import time
from pathlib import Path

_MAC = re.compile(r"^[0-9a-f]{2}([:-]?[0-9a-f]{2}){5}$", re.I)
PORTE = (9, 7)          # quelle che le schede di rete ascoltano per il pacchetto magico
VOLTE = 3               # un pacchetto UDP si puo' perdere: si manda piu' volte
MAX_SCHEDE = 6
MAX_RETI = 8
RINFRESCA = 6 * 3600    # secondi: le schede di rete si rileggono al massimo ogni 6 ore (PowerShell ci mette 1-2 s)
_CACHE: dict = {"quando": 0.0, "dati": None}


def mac_pulito(mac) -> str | None:
    """«AA-BB-CC-DD-EE-FF» -> «aa:bb:cc:dd:ee:ff». None se non e' l'indirizzo di una scheda vera."""
    testo = str(mac or "").strip()
    if not _MAC.fullmatch(testo):
        return None
    esa = re.sub(r"[:-]", "", testo).lower()
    if esa in ("000000000000", "ffffffffffff") or int(esa[:2], 16) & 1:  # vuoto, broadcast o multicast
        return None
    return ":".join(esa[i:i + 2] for i in range(0, 12, 2))


def pacchetto(mac: str) -> bytes:
    pulito = mac_pulito(mac)
    if not pulito:
        raise ValueError("indirizzo della scheda non valido")
    return b"\xff" * 6 + bytes.fromhex(pulito.replace(":", "")) * 16


def broadcast(ip, prefisso) -> str | None:
    """L'indirizzo che raggiunge tutta la rete di casa (192.168.1.47/24 -> 192.168.1.255). None se non ha senso."""
    try:
        rete = ipaddress.IPv4Network(f"{ip}/{int(prefisso)}", strict=False)
    except (ValueError, TypeError):
        return None
    if rete.prefixlen < 16 or rete.prefixlen > 30 or not rete.is_private:
        return None  # reti enormi o pubbliche: si usa solo 255.255.255.255
    return str(rete.broadcast_address)


def stessa_rete(a: dict, b: dict) -> bool:
    """Due schede (ip/prefisso) nella stessa rete di casa."""
    try:
        ra = ipaddress.IPv4Network(f"{a['ip']}/{int(a['prefisso'])}", strict=False)
        rb = ipaddress.IPv4Network(f"{b['ip']}/{int(b['prefisso'])}", strict=False)
    except (KeyError, ValueError, TypeError):
        return False
    return ra == rb


def sveglia(a: dict) -> dict:
    """Manda il pacchetto magico agli indirizzi chiesti, nella rete di questo apparecchio."""
    macs = [m for m in (mac_pulito(x) for x in (a.get("mac") or [])[:MAX_SCHEDE]) if m]
    if not macs:
        return {"ok": False, "errore": "Manca l'indirizzo della scheda di rete del PC da accendere."}
    destinazioni = ["255.255.255.255"]
    for r in (a.get("reti") or [])[:MAX_RETI]:
        try:
            indirizzo = ipaddress.IPv4Address(str(r))
        except ValueError:
            continue
        if indirizzo.is_private and str(indirizzo) not in destinazioni:
            destinazioni.append(str(indirizzo))
    mandati = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(VOLTE):
            for mac in macs:
                dati = pacchetto(mac)
                for dove in destinazioni:
                    for porta in PORTE:
                        try:
                            s.sendto(dati, (dove, porta))
                            mandati += 1
                        except OSError:
                            pass  # una rete che non c'e' (o senza permesso): si prova con le altre
            time.sleep(0.2)
    if not mandati:
        return {"ok": False, "errore": "Da qui il segnale di accensione non parte (la rete non lo permette)."}
    return {"ok": True, "mandati": mandati}


# ------------------------------------------------------------------ le schede di rete di questo PC

_PS_SCHEDE = r"""
$r = @()
foreach ($a in Get-NetAdapter -Physical -ErrorAction SilentlyContinue) {
  $ip = Get-NetIPAddress -InterfaceIndex $a.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object -First 1
  $pm = ''
  try { $pm = "$((Get-NetAdapterPowerManagement -Name $a.Name -ErrorAction Stop).WakeOnMagicPacket)" } catch {}
  $r += [pscustomobject]@{ nome = $a.Name; mac = $a.MacAddress; tipo = "$($a.PhysicalMediaType)"; descr = $a.InterfaceDescription;
                           ip = $ip.IPAddress; prefisso = $ip.PrefixLength; sveglia = $pm }
}
ConvertTo-Json -InputObject @($r) -Compress
"""
_SENZA_FILO = re.compile(r"(?i)802\.11|wi-?fi|wireless|wlan|bluetooth")


def _schede_windows() -> list[dict]:
    opzioni = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_SCHEDE], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=30, **opzioni)
    try:
        grezze = json.loads(p.stdout or "[]")
    except ValueError:
        return []
    schede = []
    for g in grezze if isinstance(grezze, list) else [grezze]:
        if not isinstance(g, dict):
            continue
        tipo = f"{g.get('tipo') or ''} {g.get('descr') or ''} {g.get('nome') or ''}"
        sveglia = str(g.get("sveglia") or "").strip().lower()
        schede.append({"nome": str(g.get("nome") or "")[:40], "mac": g.get("mac"), "ip": g.get("ip"),
                       "prefisso": g.get("prefisso"),
                       "cavo": "802.3" in str(g.get("tipo") or "") and not _SENZA_FILO.search(tipo),
                       "sveglia": True if sveglia == "enabled" else False if sveglia == "disabled" else None})
    return schede


def _avvio_rapido_windows() -> bool | None:
    """«Avvio rapido» di Windows: acceso, molti PC da spenti non ascoltano il pacchetto magico."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Power") as k:
            return bool(winreg.QueryValueEx(k, "HiberbootEnabled")[0])
    except (OSError, ImportError):
        return None


def _schede_linux() -> list[dict]:
    schede = []
    radice = Path("/sys/class/net")
    for d in sorted(radice.iterdir()) if radice.is_dir() else []:
        if d.name == "lo" or "virtual" in str(d.resolve()):
            continue
        try:
            mac = (d / "address").read_text().strip()
        except OSError:
            continue
        ip = prefisso = None
        try:
            uscita = subprocess.run(["ip", "-4", "-o", "addr", "show", "dev", d.name], capture_output=True, text=True,
                                    timeout=10).stdout
            trovato = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/(\d+)", uscita)
            if trovato:
                ip, prefisso = trovato.group(1), int(trovato.group(2))
        except (OSError, subprocess.SubprocessError):
            pass
        schede.append({"nome": d.name[:40], "mac": mac, "ip": ip, "prefisso": prefisso,
                       "cavo": not (d / "wireless").exists(), "sveglia": None})
    return schede


def leggi() -> dict:
    """Le schede di rete di questo PC (com'erano un attimo fa: si rileggono al massimo ogni 6 ore)."""
    if _CACHE["dati"] is not None and time.time() - _CACHE["quando"] < RINFRESCA:
        return _CACHE["dati"]
    dati: dict = {"schede": []}
    try:
        if os.name == "nt":
            dati = {"schede": _schede_windows(), "avvio_rapido": _avvio_rapido_windows()}
        elif os.path.isdir("/sys/class/net"):
            dati = {"schede": _schede_linux()}
    except (OSError, subprocess.SubprocessError):
        pass
    _CACHE.update(quando=time.time(), dati=dati)
    return dati


def pulisci(grezzo) -> dict | None:
    """Quello che il server conserva (anche il PC lo pulisce, ma il server non si fida): della scheda col cavo
    indirizzo fisico e rete; di quelle senza cavo solo la rete, niente indirizzo fisico (non serve)."""
    if not isinstance(grezzo, dict):
        return None
    schede = []
    for s in (grezzo.get("schede") or [])[:MAX_SCHEDE]:
        if not isinstance(s, dict):
            continue
        voce: dict = {"cavo": s.get("cavo") is True}
        try:
            ip = ipaddress.IPv4Address(str(s.get("ip") or ""))
            prefisso = int(s.get("prefisso"))
            if ip.is_private and 8 <= prefisso <= 30:
                voce.update(ip=str(ip), prefisso=prefisso)
        except (ValueError, TypeError):
            pass
        if voce["cavo"]:
            mac = mac_pulito(s.get("mac"))
            if not mac:
                continue
            voce["mac"] = mac
            if isinstance(s.get("sveglia"), bool):
                voce["sveglia"] = s["sveglia"]
        elif "ip" not in voce:
            continue
        schede.append(voce)
    pulito: dict = {"schede": schede}
    if isinstance(grezzo.get("avvio_rapido"), bool):
        pulito["avvio_rapido"] = grezzo["avvio_rapido"]
    return pulito


def per_server() -> dict | None:
    return pulisci(leggi())


def con_cavo(rete) -> list[dict]:
    """Le schede col cavo di un PC (quelle che si possono svegliare)."""
    return [s for s in ((rete or {}).get("schede") or []) if isinstance(s, dict) and s.get("cavo") and s.get("mac")]


if __name__ == "__main__":  # prova a mano: python -m app.pc_rete
    print(json.dumps({"letto": leggi(), "per_server": per_server()}, ensure_ascii=False, indent=2))
