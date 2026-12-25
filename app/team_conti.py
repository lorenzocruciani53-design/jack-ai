"""Conti di cui ci si puo' fidare (25/12/2026): prima di dare un consiglio il programma guarda se i numeri dell'azienda tornano.

Un conto sbagliato nasce quasi sempre da quello che manca o e' doppio, non dalla somma: movimenti senza «entrata» o «uscita», lo stesso
estratto conto importato due volte, un mese senza spese, stipendi e tasse mai segnati, 15.000 al posto di 150,00. Qui si trovano queste cose;
le vede chi gestisce nella pagina Conti, e Jack le dice accanto al parere. Le frasi della pagina stanno in static/team-schede.js."""
from __future__ import annotations

import re
import statistics
from bisect import bisect_left
from collections import Counter
from datetime import date, timedelta

from . import team, team_schede

OGNI = {"Mese": 1, "2 mesi": 2, "3 mesi": 3, "6 mesi": 6, "Anno": 12}
_TASSE = re.compile(r"\btass|\biva\b|\bf24\b|\binps\b|\binail\b|\birpef\b|\bires\b|\birap\b|\bimu\b|\btribut|\bimpost|\bcontribut|\bagenzia delle entrate\b")
_STIPENDI = re.compile(r"\bstipend|\bpagh[ae]\b|\bbust[ae] paga\b|\bsalar|\bdipendent|\bpersonale\b|\bcompens|\bcollaborator|\boperai")
COSTI_DEL_BILANCIO = ("acquisti", "servizi", "personale", "affitti", "altri", "ammortamenti", "interessi", "tasse")
DUE_COLONNE = ({"id": "in_uscita", "nome": "Solo uscite (dare, addebiti)"}, {"id": "in_entrata", "nome": "Solo entrate (avere, accrediti)"})


def col_verso(v: dict) -> dict:
    """«-120» e' un'uscita di 120: con il meno l'importo entrava nelle somme al contrario."""
    if isinstance(v.get("importo"), (int, float)) and v["importo"] < 0:
        v["importo"], v["verso"] = -v["importo"], "Uscita"
    return v


def due_colonne(entrata: dict) -> dict:
    """Gli estratti conto con una colonna per le uscite e una per le entrate."""
    fuori, dentro = entrata.pop("in_uscita", None), entrata.pop("in_entrata", None)
    for x, verso in ((fuori, "Uscita"), (dentro, "Entrata")):
        try:
            n = team_schede._numero(x)
        except ValueError:
            n = None
        if n:
            entrata |= {"importo": abs(n), "verso": verso}
    return entrata


def uguale(v: dict) -> tuple:
    return (str(v.get("data") or "")[:10], v.get("importo"), v.get("verso") or "", " ".join(str(v.get("descrizione") or "").lower().split()))


def senza_doppioni(gia: list[dict], nuove: list[dict]) -> list[dict]:
    """Le righe del file che non ci sono ancora. Due caffe' uguali nello stesso giorno restano due: si toglie solo quello che c'e' gia' tante volte."""
    ci_sono = Counter(uguale(r["valori"]) for r in gia)
    uscita = []
    for r in nuove:
        k = uguale(r["valori"])
        if ci_sono[k] > 0:
            ci_sono[k] -= 1
        else:
            uscita.append(r)
    return uscita


_CARTE = re.compile(r"(?i)\bbilancio\b|\bconto economico\b|\bstato patrimoniale\b|\bestratto conto\b|\bbust[ae] paga\b|\bcedolin[oi]\b|\bfattur[ae]\b|\bF24\b|\bpartita iva\b|\bP\.? ?IVA\b|\bsaldo contabile\b|\bdichiarazione dei redditi\b|\bstipendi\w*\b")


FOTO_PIU_TARDI = ("Questa foto adesso non riesco a guardarla. Sei in un Team, quindi le foto le mando solo a chi non conserva i dati, e in questo momento è tutto occupato. "
                  "Riprova più tardi, oppure scrivimi qui i numeri: ci lavoro subito.")


NIENTE_DA_SCRIVERE = "Non ho ancora scritto niente: la foto di prima non sono riuscito a leggerla. Rimandamela, oppure scrivimi qui i numeri e li metto subito."


def foto_mai_letta(chiesto: str, history: list[dict]) -> bool:
    """«Scrivilo nei Conti» dopo una foto non letta: non c'e' niente da scrivere, e un'AI rispondeva frasi senza senso (25/12/2026)."""
    ultima = next((m.get("content") for m in reversed(history or []) if m.get("role") == "assistant"), "")
    return (isinstance(ultima, str) and ultima.strip() == FOTO_PIU_TARDI and len(chiesto) <= 80 and not re.search(r"\d", chiesto)
            and bool(re.search(r"(?i)\b(?:scriv|segn|mett|registr|salv|inser|aggiung)\w*", chiesto)))


def bilancio_di_prima(piatta: str, history: list[dict]) -> bool:
    """«Scrivilo nei Conti», dopo che Jack ha appena letto un bilancio (di solito da una foto): «lo» e' quel bilancio."""
    ultima = next((m.get("content") for m in reversed(history or []) if m.get("role") == "assistant"), "")
    if not isinstance(ultima, str) or len(piatta) > 120 or re.search(r"\b(?:e-?mail|lettera|messaggio|post)\b", piatta) or re.search(r"\d", re.sub(r"\b(?:19|20)\d\d\b", "", piatta)):
        return False
    ordine = _SCRIVI.search(piatta) and (re.search(r"\b(?:segna|scrivi|aggiungi|metti|registra|inserisci|salva)(?:l[oaie]|mel[oaie])\b|\bconti\b|\bbilancio\b", piatta))
    return bool(ordine and re.search(r"(?i)\bbilancio\b", ultima) and re.search(r"(?i)\bricavi\b|\bfatturato\b", ultima) and len(re.findall(r"\d{1,3}(?:[.\s]\d{3})+|\d{4,}", ultima)) >= 4)


def anno_del_bilancio(piatta: str, history: list[dict]) -> str:
    """L'anno detto adesso, o l'unico scritto nella risposta di prima. '' se non si sa: allora si chiede."""
    ultima = next((m.get("content") for m in reversed(history or []) if m.get("role") == "assistant"), "")
    for testo in (piatta, ultima if isinstance(ultima, str) else ""):
        anni = set(re.findall(r"(?<![\d.,])(?:19|20)\d\d(?![\d.,]\d|\d)", testo))
        if anni:
            return anni.pop() if len(anni) == 1 else ""
    return ""


def nel_team(username: str) -> bool:
    return bool(username) and bool(team.attivo(team.di(username)))


def carte_riservate(username: str, testo: str) -> bool:
    """Un allegato coi conti dell'azienda, mandato da chi e' in un Team."""
    return bool(username and _CARTE.search(testo[:60_000]) and team.attivo(team.di(username)))


def _righe(t: dict, scheda: str) -> list[dict]:
    if "conti" not in t["moduli"]:
        return []
    return team_schede._leggi(t["id"], "conti", scheda)["righe"]


def _in_corso(v: dict, oggi: date) -> bool:
    return (not v.get("fino_al") or v["fino_al"] >= oggi.isoformat()) and (not v.get("dal") or v["dal"] <= oggi.isoformat())


def previste(t: dict, oggi: date) -> dict:
    """Quello che esce ogni mese di sicuro: spese fisse e persone. «minimo»: di qualcuno si sa solo lo stipendio lordo, che costa di piu'."""
    fissi = sum(v["importo"] / OGNI.get(v.get("ogni") or "Mese", 1) for r in _righe(t, "fissi") if (v := r["valori"]).get("importo") and _in_corso(v, oggi))
    persone, minimo = 0.0, []
    for r in _righe(t, "personale"):
        v = r["valori"]
        if not _in_corso(v, oggi):
            continue
        if v.get("costo_mese"):
            persone += v["costo_mese"]
        else:
            persone += (v.get("lordo_anno") or 0) / 12
            minimo.append(v.get("nome") or "")
    return {"fissi": round(fissi, 2), "persone": round(persone, 2), "tutto": round(fissi + persone, 2), "minimo": minimo}


def strani(mov: list[dict]) -> list[dict]:
    """Importi dieci volte piu' grandi del solito per la stessa voce: di solito e' una virgola persa (15.000 per 150,00)."""
    gruppi: dict[tuple, list[dict]] = {}
    for r in mov:
        v = r["valori"]
        if v.get("importo") and v.get("verso"):
            gruppi.setdefault((v["verso"], str(v.get("categoria") or v.get("descrizione") or "").strip().lower()), []).append(r)
    uscita = []
    for righe in gruppi.values():
        if len(righe) >= 4:
            mezzo = statistics.median(r["valori"]["importo"] for r in righe)
            uscita += [r for r in righe if r["valori"]["importo"] >= 10 * mezzo and r["valori"]["importo"] >= 500]
    return uscita


def bilancio_storto(v: dict) -> float:
    """Di quanto non torna: ricavi meno costi deve fare l'utile scritto. 0 se torna o se mancano i numeri per saperlo."""
    costi = [v[c] for c in COSTI_DEL_BILANCIO if v.get(c) is not None]
    if v.get("ricavi") is None or v.get("utile") is None or not costi:
        return 0.0
    diff = round(v["ricavi"] - sum(costi) - v["utile"], 2)
    return diff if abs(diff) > 2 else 0.0   # i bilanci sono arrotondati all'euro


_OGNI_TANTO = r"(?:al|ogni|a) (?:mese|trimestre|semestre)|\bmensil\w+|\b(?:l'|all'|ogni |un )anno\b|\bannu[aoei]\w*|\bogni (?:due|tre|sei|[236]) mesi\b"
_PERSONA = re.compile(r"\bdipendent\w*|\bpersonale\b|\bstipend\w*|\boperai\w*|\bcollaborator\w*|\bcommess[aeio]\b|\bbust[ae] paga\b|\blord[oi]\b|\bcontributi compresi\b|\btutto compreso\b|\bnett[oi]\b|\bprende\b")
_SPESA = re.compile(r"\baffitt\w*|\bcanon\w*|\bleasing\b|\bnoleggi\w*|\bassicurazion\w*|\babbonament\w*|\brat[ae]\b|\bbollett\w*|\bcommercialista\b|\btelefon\w*|\binternet\b|\bluce\b|\bgas\b|\bspes[ae] fiss[ae]\b|\bsoftware\b|\bpulizi\w+")
_SCRIVI = re.compile(r"\b(?:segna|scrivi|aggiungi|metti|registra|inserisci|salva)(?:l[oaie]|mel[oaie]|ti)?\b")


def dove_scrivere(piatta: str) -> str:
    """«Marta ci costa 2.400 al mese, segnalo» va tra le persone, non tra i movimenti di oggi. '' se non e' una cosa da scrivere qui."""
    if not _SCRIVI.search(piatta) or not re.search(r"\d", piatta):
        return ""
    if re.search(r"\bbilancio\b", piatta) and re.search(r"\b(?:19|20)\d\d\b", piatta) and re.search(r"\bricavi|\butile|\bperdita|\bcosti|\bfatturato", piatta):
        return "bilanci"
    ogni = re.search(_OGNI_TANTO, piatta) or re.search(r"\bspes[ae] fiss[ae]\b", piatta)
    if not ogni:
        return ""
    if _PERSONA.search(piatta) and not re.search(r"\bspes[ae] fiss[ae]\b", piatta) or re.search(r"\bche [a-z]+ (?:ci |mi )?costa\b", piatta) and not _SPESA.search(piatta):
        return "personale"
    return "fissi" if _SPESA.search(piatta) else ""


def cosa_legge(piatta: str) -> str:
    """«Quanto ci costano i dipendenti?», «quali spese fisse abbiamo?»"""
    if re.search(r"\bspes[ae] fiss[ae]\b|\bcosti fissi\b", piatta):
        return "fissi"
    return "personale" if re.search(r"\b(?:quanto|quali|cosa)\b.{0,30}\b(?:cost\w+|spend\w+|pag\w+)\b.{0,30}\b(?:dipendent\w+|personale|stipendi|operai|persone|collaborator\w+)\b|\bcosto del(?:le|la|l)? ?(?:personale|persone|dipendenti)\b", piatta) else ""


COME_SI_SCRIVE = {
    "fissi": "cosa, importo (quello che si paga ogni volta, NON diviso per i mesi), ogni (Mese, 2 mesi, 3 mesi, 6 mesi o Anno), categoria",
    "personale": "nome, costo_mese SOLO se dice che è il costo per l'azienda o tutto compreso; se dice lo stipendio lordo all'anno usa lordo_anno. Il netto in busta NON è nessuno dei due: chiedi il costo per l'azienda",
    "bilanci": "anno, ricavi, acquisti, servizi, personale, affitti, altri, ammortamenti, interessi, tasse, utile (una perdita col meno), debiti, liquidita. Scrivi solo le voci dette, con gli importi esatti, senza calcolare quelle che mancano",
}


def da_scrivere(t: dict, scheda: str, oggi: date) -> str:
    ci_sono = "; ".join(f"{r['valori'].get('cosa') or r['valori'].get('nome') or int(r['valori'].get('anno') or 0)} [id {r['id']}]" for r in _righe(t, scheda)[:40])
    return (f"DA SCRIVERE SUBITO nella scheda conti.{scheda} (c'è, si può scrivere): strumento team_schede, modulo conti, scheda {scheda}, valori: {COME_SI_SCRIVE[scheda]}."
            + (f"\nCi sono già: {ci_sono}. Se è una di queste cambia quella (azione modifica col suo id), non farne una uguale." if ci_sono else " Azione aggiungi."))


def lista(t: dict, scheda: str, oggi: date) -> str:
    """Le spese fisse o le persone, col totale gia' fatto."""
    from .team_consigli import _n
    p, righe = previste(t, oggi), [r["valori"] for r in _righe(t, scheda) if _in_corso(r["valori"], oggi)]
    nome = {"fissi": "SPESE FISSE", "personale": "COSTO DELLE PERSONE"}[scheda]
    if not righe:
        return f"{nome}: la scheda è vuota. Dillo, e di' che basta dirti le voci con gli importi e le scrivi tu."
    if scheda == "fissi":
        return (f"{nome}, in totale {_n(p['fissi'])} € al mese ({_n(p['fissi'] * 12)} € l'anno):\n"
                + "\n".join(f"- {v.get('cosa')}: {_n(v['importo'])} € ogni {(v.get('ogni') or 'Mese').lower()}" if v.get("importo") else f"- {v.get('cosa')}: importo da scrivere" for v in righe[:40]))
    return (f"{nome}, in totale {_n(p['persone'])} € al mese ({_n(p['persone'] * 12)} € l'anno)" + (f", ma è un MINIMO: di {', '.join(p['minimo'][:5])} si sa solo lo stipendio lordo, i contributi sono da aggiungere" if p["minimo"] else "") + ":\n"
            + "\n".join(f"- {v.get('nome')}: " + (f"{_n(v['costo_mese'])} € al mese, tutto compreso" if v.get("costo_mese") else f"{_n(v['lordo_anno'])} € lordi l'anno, costo per l'azienda da chiedere al consulente del lavoro" if v.get("lordo_anno") else "costo da scrivere") for v in righe[:40]))


def controlla(t: dict, mesi: list[dict], oggi: date) -> list[dict]:
    """Le cose che falsano i conti, le piu' gravi prima. mesi: quelli di team_consigli.numeri, dal piu' recente."""
    mov = _righe(t, "movimenti")
    cose: list[dict] = []

    def metti(tipo: str, righe=(), grave=True, **altro):
        cose.append({"tipo": tipo, "n": len(righe), "grave": grave, "righe": list(righe)[:30], **altro})

    if not mov:
        if not previste(t, oggi)["tutto"]:
            metti("vuoto")
    else:
        v_ = lambda r: r["valori"]  # noqa: E731
        if x := [r for r in mov if v_(r).get("importo") and not v_(r).get("verso")]:
            metti("senza_verso", x)
        if x := [r for r in mov if not v_(r).get("importo")]:
            metti("senza_importo", x)
        if x := [r for r in mov if v_(r).get("importo") and not v_(r).get("data")]:
            metti("senza_data", x)
        visti, doppi = set(), []
        for r in mov:
            if v_(r).get("importo") and v_(r).get("data"):
                if (k := uguale(v_(r))) in visti:
                    doppi.append(r)
                visti.add(k)
        if doppi:
            metti("doppioni", doppi, euro=round(sum(v_(r)["importo"] for r in doppi), 2))
        if x := strani(mov):
            metti("strani", x)
        if x := [r for r in mov if str(v_(r).get("data") or "")[:10] > oggi.isoformat()]:
            metti("futuri", x, grave=False)
        interi = mesi[1:]
        pieni = [i for i, m in enumerate(interi) if m["ci_sono"]]
        if pieni:
            buchi = [m["mese"].isoformat() for m in interi[:max(pieni)] if not m["ci_sono"]]
            if buchi:
                metti("mesi_vuoti", mesi=buchi)
            if x := [m["mese"].isoformat() for m in interi if m["ci_sono"] and not m["uscite"]]:
                metti("senza_uscite", mesi=x)
            if x := [m["mese"].isoformat() for m in interi if m["ci_sono"] and not m.get("cassa") and m["incassato"] > m["entrate"] + 1]:
                metti("incassi_fuori", mesi=x, euro=round(sum(m["incassato"] - m["entrate"] for m in interi if m["ci_sono"] and not m.get("cassa") and m["incassato"] > m["entrate"] + 1), 2))
        testi = [f"{v_(r).get('categoria') or ''} {v_(r).get('descrizione') or ''}".lower() for r in mov if v_(r).get("verso") == "Uscita"]
        fissi = [f"{r['valori'].get('categoria') or ''} {r['valori'].get('cosa') or ''}".lower() for r in _righe(t, "fissi")]
        if testi and len(pieni) >= 2 and not any(_TASSE.search(x) for x in testi + fissi):
            metti("senza_tasse")
        dipendenti = any(m["ruolo"] == "dipendente" for m in t["membri"].values())
        if testi and dipendenti and not _righe(t, "personale") and not any(_STIPENDI.search(x) for x in testi + fissi):
            metti("senza_stipendi")
    attese = previste(t, oggi)
    if attese["minimo"]:
        metti("costo_persone", grave=False, nomi=attese["minimo"][:5])
        cose[-1]["n"] = len(attese["minimo"])
    for r in _righe(t, "bilanci"):
        if diff := bilancio_storto(r["valori"]):
            metti("bilancio", [r], anno=int(r["valori"].get("anno") or 0), euro=diff)
    return sorted(cose, key=lambda c: not c["grave"])


def _elenco_mesi(mesi: list[str]) -> str:
    from .team_accanto import _MESI
    return ", ".join(f"{_MESI[int(m[5:7]) - 1]} {m[:4]}" for m in mesi)


def a_parole(cose: list[dict]) -> str:
    """La nota per Jack: che cosa rende incerti i conti, e come dirlo."""
    from .team_consigli import _n
    frasi = {
        "vuoto": lambda c: "nei Conti non c'è ancora niente: entrate, uscite, spese fisse e costo delle persone sono da scrivere",
        "senza_verso": lambda c: f"{c['n']} movimenti senza scritto se sono entrate o uscite: NON sono nei conti qui sopra",
        "senza_importo": lambda c: f"{c['n']} movimenti senza importo",
        "senza_data": lambda c: f"{c['n']} movimenti senza data: NON sono nei conti dei mesi",
        "doppioni": lambda c: f"{c['n']} movimenti che sembrano scritti due volte ({_n(c['euro'])} €): se lo sono, i conti qui sopra sono sbagliati di quella cifra",
        "strani": lambda c: "importi molto più grandi del solito, forse una virgola persa: " + ", ".join(f"{r['valori'].get('descrizione')} {_n(r['valori']['importo'])} €" for r in c["righe"][:3]),
        "futuri": lambda c: f"{c['n']} movimenti con una data che deve ancora venire",
        "mesi_vuoti": lambda c: f"mesi senza niente segnato: {_elenco_mesi(c['mesi'])}",
        "senza_uscite": lambda c: f"mesi con le entrate ma senza nessuna spesa, lasciati fuori dalla media: {_elenco_mesi(c['mesi'])}",
        "incassi_fuori": lambda c: f"fatture segnate come pagate per {_n(c['euro'])} € in più delle entrate scritte nei Conti: manca qualche entrata",
        "senza_tasse": lambda c: "tra le uscite non ci sono tasse, IVA o contributi: quello che resta davvero è MENO di quanto sembra",
        "senza_stipendi": lambda c: "ci sono dipendenti ma nessuno stipendio tra le uscite: quello che resta davvero è MENO di quanto sembra",
        "costo_persone": lambda c: f"di {', '.join(c['nomi'])} si sa solo lo stipendio e non quanto costa in tutto all'azienda: il costo vero è più alto",
        "bilancio": lambda c: f"il bilancio {c['anno']} non torna: ricavi meno costi non fa l'utile scritto, ballano {_n(abs(c['euro']))} €",
    }
    if not cose:
        return "QUANTO SONO PRECISI I CONTI: il controllo non ha trovato buchi né doppioni."
    return ("QUANTO SONO PRECISI I CONTI, controllato dal programma:\n" + "\n".join("- " + frasi[c["tipo"]](c) for c in cose[:6])
            + ("\nQuindi il parere è PROVVISORIO: dillo in una frase, di' quale di queste cose cambia di più il risultato e chiedi di sistemare quella. Non riempire i buchi con numeri tuoi." if any(c["grave"] for c in cose) else ""))


def pagina(username: str, oggi: date | None = None) -> dict:
    """Per la pagina Conti: che cosa sistemare e chi vede questi dati."""
    from . import team_consigli
    t = team.di(username)
    if not t or team.livello(t, username, "conti") != "gestisce":
        raise ValueError("Non hai il permesso per questo.")
    oggi = oggi or team_schede.oggi_in_italia()
    cose = controlla(t, team_consigli.numeri(t, username, oggi)["mesi"], oggi)
    for c in cose:
        c["righe"] = [team_schede._visibile(r, "conti", "bilanci" if c["tipo"] == "bilancio" else "movimenti", "gestisce", username) for r in c["righe"]]
    return {"cose": cose, "vedono": [u for u in t["membri"] if team.livello(t, u, "conti") != "niente"]}


# ------------------------------------------------------------------------------------------ le cifre nella risposta
_EURO = re.compile(r"(?<![\d.,])(\d{1,3}(?:[. \u00a0\u2009\u202f]\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?)\s*(?:€|euro\b)")


def _cifre(testo: str) -> list[float]:
    return [float(re.sub(r"[. \u00a0\u2009\u202f]", "", x).replace(",", ".")) for x in _EURO.findall(testo)]


def cifre_nuove(risposta: str, fonti: str) -> list[str]:
    """Gli importi in euro della risposta che non vengono da nessuna parte: ne' scritti nei dati, ne' somma, differenza, multiplo per i mesi
    o arrotondamento («circa») di quelli. Gli importi sotto i 50 euro si lasciano stare."""
    vere = sorted(set(_cifre(fonti)), reverse=True)
    grandi = [x for x in vere if x >= 50][:40]
    buone = set(vere)
    percento = {float(x.replace(",", ".")) for x in re.findall(r"(\d{1,2}(?:,\d+)?) ?%", risposta)}   # solo le percentuali che la risposta dice
    for i, a in enumerate(grandi):
        buone |= {a * k for k in (2, 3, 6, 12, 1.22)} | {a / k for k in (1.22, 2, 3, 6, 12)} | {a * (k if su else 100 - k) / 100 for k in percento for su in (True, False)}
        buone |= {x for b in grandi[i + 1:] for x in (a + b, a - b)}
    ordinate, fuori = sorted(buone), []
    risposta = re.sub(r"```.*?(?:```|$)", "", risposta, flags=re.S)
    for x in _EURO.finditer(risposta):
        n = _cifre(x[0])[0]
        i = bisect_left(ordinate, n)
        vicino = min((abs(n - y) for y in ordinate[max(0, i - 1):i + 1]), default=1e9)
        circa = re.search(r"(?i)\b(?:circa|quasi|oltre|intorno|attorno|più di|poco)\b[^.]{0,12}$", risposta[max(0, x.start() - 30):x.start()])
        if n >= 50 and vicino > max(1.0, n * (0.04 if circa else 0.002)) and x[0] not in fuori:
            fuori.append(x[0])
    return fuori


RIFALLO = ("(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono importi che non escono dai dati dell'azienda né dai conti già fatti: {cifre}. Riscrivi tutta la risposta usando solo gli importi della nota coi dati veri; dove il dato non c'è, "
           "scrivi che manca. Se è una stima, di' chiaramente che è una stima e da quali numeri parte. Non parlare di questo controllo.")
E_STIMA = "Da controllare prima di decidere, perché non esce dai tuoi conti: {cifre}."
