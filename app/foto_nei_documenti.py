"""«Per ogni quadro la foto, il titolo, le misure e il prezzo»: le foto vere dentro a un Word, a un PDF o a una presentazione (2/1/2027, con un'AI vera).

L'AI nel documento scriveva «[foto: 1.jpg]», e nella risposta diceva «con le foto». Adesso quel segno vale: la foto sta sul computer dell'utente, il PC la manda gia' piccola (foto_per_documento.py) e documenti.py la disegna
al suo posto, in una riga o in una casella della tabella. Se una foto non c'e' lo si dice all'AI una volta, con i nomi di quelle che ci sono; se l'utente ha detto che cosa scrivere al suo posto («foto da fare») ci va quello.
Solo codice, sul server."""
from __future__ import annotations

import base64
import binascii
import re

from . import documenti, estranei, nella_cartella

DA_VERSIONE = 29
QUANTE = 80
INSIEME = 12   # foto_per_documento.INSIEME: di la' la parte PC, che qui non si importa
_TIPI = r"\.(?:jpe?g|png|webp|heic|heif|gif|bmp|tiff?)"
_SEGNO = re.compile(r"!\[[^\]\n]{0,200}\]\((?P<m>[^)\n]{1,300})\)|[\[(<]\s?(?:foto|immagine|image|photo|img|figura|fotografia)\s?(?:\d{1,3}\s?)?[:=]\s{0,3}(?P<f>[^\])>\n]{1,300})[\])>]", re.I)
_NOME = re.compile(rf"\s{{0,3}}[\"'«]?(?P<n>[^\"«»\n]{{1,280}}?{_TIPI})(?!\w)", re.I)
_SOLO_NOME = re.compile(rf"\s{{0,3}}[^\n|\"«»]{{1,200}}{_TIPI}\s{{0,3}}", re.I)
_COLONNA_FOTO = re.compile(r"\s{0,3}(?:foto(?:grafi[ae])?|immagin[ei]|image|photo|picture|figura)\s{0,3}", re.I)
_SCRITTO_INVECE = (re.compile(r"\bfoto\b[^.\n«\"“]{0,100}\bscritt[oa]\s[«\"“']([^»\"”'\n]{2,60})[»\"”']", re.I), re.compile(r"\bscriv\w{1,4}\s[«\"“']([^»\"”'\n]{2,60})[»\"”'][^.\n]{0,60}\b(?:dove|se|quando)\b[^.\n]{0,30}\bfoto\b", re.I))
_CON_LE_FOTO = re.compile(r"\b(?:foto(?:grafi[ae])?|immagin[ei]|photos?|pictures?)\b", re.I)
_UN_DOCUMENTO = re.compile(r"\b(?:word|docx?|pdf|documento|catalogo|relazione|scheda|schede|volantino|album|report|inventario|opuscolo|ricettario|libretto|stampare)\b", re.I)
_UNA_PRESENTAZIONE = re.compile(r"\b(?:power ?point|pptx?|diapositiv\w|slides?|presentazion[ei]\s(?:in|con|power|per|di|sul|a\s))", re.I)
_ELENCO = re.compile(r"(?m)^(?:[^\n:(]{1,40}: )?(?P<dove>[^\n:(]{1,200}?) \([^()\n]{1,300}\): \d{1,6} cartell[ae], \d{1,6} file")


def _le_foto(x) -> list[str]:
    """I nomi delle foto di un testo, com'e' scritto."""
    fuori = []
    for m in _SEGNO.finditer(str(x)[:200_000]) if isinstance(x, str) and ("[" in x or "(" in x or "<" in x) else ():
        if (t := m["m"] or m["f"]) and not re.match(r"\s*(?:https?:|data:|/media/)", t) and (n := _NOME.match(t)):
            fuori.append(n["n"].strip())
    return fuori


def _tabella_coi_segni(righe):
    """Nella colonna «Foto» il nome da solo («1.jpg») vale come il segno."""
    if not isinstance(righe, list) or len(righe) < 2 or not isinstance(righe[0], list):
        return righe
    quali = {j for j, x in enumerate(righe[0]) if isinstance(x, str) and _COLONNA_FOTO.fullmatch(x)}
    return [righe[0]] + [[f"[foto: {c.strip()}]" if j in quali and isinstance(c, str) and _SOLO_NOME.fullmatch(c) else c for j, c in enumerate(r)] if isinstance(r, list) else r for r in righe[1:]] if quali else righe


def _dappertutto(x, cambia, fondo: int = 0):
    if isinstance(x, str):
        return cambia(x)
    if isinstance(x, list) and fondo < 6:
        return [_dappertutto(v, cambia, fondo + 1) for v in x]
    if isinstance(x, dict) and fondo < 6:
        return {k: _dappertutto(v, cambia, fondo + 1) for k, v in x.items()}
    return x


def viste(stato: dict, azione: str, esito: dict, chiesto) -> None:
    """La cartella con le foto appena guardata: si tiene a mente, e se l'utente vuole un documento con le foto l'AI sa come si mettono."""
    testo = str(esito.get("testo") or "")[:60_000]
    if azione != "elenca" or not (m := _ELENCO.match(testo)) or not (foto := re.findall(rf"(?mi)^- ([^\n/\\]{{1,200}}{_TIPI}) —", testo)):
        return
    dove = m["dove"].strip()
    stato.setdefault("cartelle_di_foto", {})[dove] = set(foto)
    if len(foto) <= QUANTE and _CON_LE_FOTO.search(str(chiesto or "")[:6000]) and _UNA_PRESENTAZIONE.search(str(chiesto or "")[:6000]):
        esito["testo"] = str(esito.get("testo")) + f"\n(Per mettere una di queste foto in una diapositiva: crea_presentazione, e fra i «punti» di quella diapositiva scrivi [foto: {dove}/{foto[0]}]. Ci va la foto vera, accanto al testo.)"
    elif len(foto) <= QUANTE and _CON_LE_FOTO.search(str(chiesto or "")[:6000]) and _UN_DOCUMENTO.search(str(chiesto or "")[:6000]):
        esito["testo"] = str(esito.get("testo")) + f"\n(Per mettere una di queste foto in un Word o in un PDF: crea_file, e dove va la foto scrivi [foto: {dove}/{foto[0]}]. Ci va la foto vera. Se di una cosa la foto non c'e', la cosa ci va lo stesso.)"


def dove_stanno(stato: dict, nomi: list[str]) -> str:
    """La cartella, fra quelle guardate in questa risposta, che ha quelle foto. "" = non si sa."""
    voti = {d: len(ci & set(nomi)) for d, ci in (stato.get("cartelle_di_foto") or {}).items()}
    return max(voti, key=voti.get) if voti and max(voti.values()) else ""


def invece(chiesto) -> str:
    """«mettilo lo stesso con scritto «foto da fare»»: che cosa va al posto di una foto che non c'e'."""
    return next((m[1].strip() for come in _SCRITTO_INVECE if (m := come.search(str(chiesto or "")[:6000]))), "")


async def prepara(stato: dict, a: dict, formato: str, pc, chiedi) -> tuple[dict, str, str]:
    """(gli argomenti di crea_file coi segni pronti per documenti.py, la nota per Jack, il rifiuto). pc: il computer, o il perche' non c'e'."""
    documenti.FOTO.set({})
    if formato not in ("word", "pdf", "presentazione") or not isinstance(a, dict):
        return a, "", ""
    if isinstance(a.get("diapositive"), list):   # {"titolo", "punti", "foto": ["Immagini/rocca/torre.jpg"]}: anche cosi' si capisce
        a = {**a, "diapositive": [{**d, "punti": [*([p] if isinstance(p := d.get("punti") or [], str) else p), *(f if isinstance(f, str) and f.lstrip().startswith("[") else f"[foto: {f}]" for f in ([d["foto"]] if isinstance(d["foto"], str) else d["foto"]) if isinstance(f, str) and f.strip())]}
                                  if isinstance(d, dict) and isinstance(d.get("foto"), (str, list)) else d for d in a["diapositive"]]}
    a = {**a, **({"tabella": _tabella_coi_segni(a["tabella"])} if isinstance(a.get("tabella"), list) else {})}
    parti = {k: a[k] for k in ("sezioni", "tabella", "diapositive") if a.get(k)}
    nomi: list[str] = []
    _dappertutto(parti, lambda x: nomi.extend(_le_foto(x)) or x)
    nomi = list(dict.fromkeys(nomi))
    if not nomi:
        return a, "", ""
    al_posto, trovate, mancano, ci_sono = invece(estranei.intera(stato)), {}, [], []
    senza = "" if isinstance(pc, dict) else "qui non c'e' un computer collegato dove prenderle"
    if isinstance(pc, dict) and str(pc.get("versione") or "").isdigit() and int(pc["versione"]) < DA_VERSIONE:
        senza = f"Jack su {pc.get('nome') or 'quel computer'} e' una versione vecchia e non le sa mandare: chiudendolo e riaprendolo si aggiorna"
    if not senza:
        cartella, lato = dove_stanno(stato, [re.split(r"[\\/]", n)[-1] for n in nomi]), 1200 if len(nomi) <= 8 else 900 if len(nomi) <= 24 else 640
        for da in range(0, min(len(nomi), QUANTE), INSIEME):
            gruppo = nomi[da:da + INSIEME]
            esito = await chiedi({"azione": "foto_piccole", "file": gruppo, "lato": lato, **({"cartella": cartella} if cartella and not any(re.search(r"[\\/]", n) for n in gruppo) else {})})
            if not esito.get("ok"):
                mancano += [[n, str(esito.get("errore") or "")[:160]] for n in gruppo]
                continue
            for f in esito.get("foto") or []:
                try:
                    trovate[str(f["chiesta"])] = (base64.b64decode(f["dati"]), max(1, int(f["largo"])), max(1, int(f["alto"])))
                except (KeyError, TypeError, ValueError, binascii.Error):
                    mancano.append([str(f.get("chiesta")), "non si legge"])
            mancano += [list(x) for x in esito.get("mancano") or []]
            ci_sono = ci_sono or [str(x) for x in esito.get("ci_sono") or []]
        mancano += [[n, f"piu' di {QUANTE} foto in un documento non ci stanno"] for n in nomi[QUANTE:]]
        peso = 0
        for n in list(trovate):   # il documento intero deve passare dal filo col computer
            peso += len(trovate[n][0])
            if peso > nella_cartella.MASSIMO * 0.8:
                del trovate[n]
                mancano.append([n, "insieme alle altre pesa troppo"])
    chi = ", ".join(f"«{n}»" for n, _p in mancano[:12])
    if (senza or mancano and not al_posto) and not stato.get("foto_dette"):
        stato["foto_dette"] = True
        return a, "", (f"NON CREATO ANCORA: le foto non posso metterle, {senza}. Rifai la chiamata senza quei segni, e dillo all'utente in una frase." if senza else
                       f"NON CREATO ANCORA: non trovo {'la foto' if len(mancano) == 1 else 'le foto'} {chi} ({str(mancano[0][1])[:160]}). " + (f"In quella cartella ci sono: {', '.join(ci_sono)}. " if ci_sono else "")
                       + "Se il nome e' un altro correggilo; se la foto non c'e' davvero, al posto del segno scrivi quello che ha detto l'utente (o «foto da fare») e diglielo. Poi ripeti la chiamata.")
    numeri = {n: str(i) for i, n in enumerate(trovate, 1)}

    def cambia(x: str) -> str:
        def uno(m):
            n = _le_foto(m[0])
            return m[0] if not n else f"[foto:{numeri[n[0]]}]" if n[0] in numeri else al_posto or "(foto non trovata)"
        return _SEGNO.sub(uno, x) if "[" in x or "(" in x or "<" in x else x
    a = {**a, **_dappertutto(parti, cambia)}
    documenti.FOTO.set({numeri[n]: f for n, f in trovate.items()})
    nota = f" Dentro ci sono {len(trovate)} foto vere, prese dal computer." if len(trovate) > 1 else " Dentro c'e' la foto vera, presa dal computer." if trovate else ""
    if mancano or senza:
        nota += f" ATTENZIONE, dillo all'utente: senza foto {chi or 'il documento'}" + (f" (al suo posto c'e' scritto «{al_posto}»)" if al_posto and mancano else "") + "."
    return a, nota, ""


def col_testo(a: dict) -> str:
    """pc_file_cambia, «scrivi», su un Word o un PDF: li' le foto non si mettono."""
    nome = a.get("file")
    nome = str(nome[0] if isinstance(nome, list) and nome else nome or "")
    if a.get("azione") == "scrivi" and "dati" not in a and re.search(r"\.(?:docx|pdf)\s*$", nome, re.I) and _le_foto(a.get("testo")):
        return "NON SCRITTO ANCORA: le foto dentro a un documento le mette crea_file (formato word o pdf), con gli stessi segni [foto: cartella/nome.jpg]. Chiama quello, con lo stesso contenuto."
    return ""
