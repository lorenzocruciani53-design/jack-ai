"""La divisione e' gia' decisa, e la fa l'app: subito, non quando l'AI sta per chiudere (26/12/2026).

Provando con un'AI vera: «mi fai una cartella per ogni materia…», ventun file. Sotto l'elenco c'erano gia' le chiamate giuste, con scritto «falle tutte insieme»: lei ne ha fatte altre, ha smistato per tipo, ha
sbagliato i nomi delle cartelle, e l'app interveniva solo alla fine, quando i file non erano piu' dov'erano. Quello che e' sicuro non ha bisogno di lei.
- adesso():           gli spostamenti sicuri, tutti insieme, appena vista la cartella: li fa al_posto_suo.subito, coi permessi di sempre;
- per_gruppi():       «le foto in una cartella per ogni anno»: le divide il PC, che la data la legge, e di nessun file c'e' da capire dove va. Solo se la richiesta dice quello e basta: «quelle di Anna», «solo il 2024» li decide l'AI;
- quella_chiesta():   la cartella che ha davanti e' proprio quella di cui parla l'utente, e si sa dove vanno le cartelle nuove. Guardando il Desktop per cercarne un'altra non si sposta niente;
- nota():             dopo, per l'AI: che cosa e' gia' al suo posto, che cosa resta e perche'. Cosi' non lo rifa', e lo racconta giusto;
- o_la_fa_vedere():   «fammi vedere prima»: all'AI arriva la divisione da mostrare, senza chiamate. ferma() rimanda indietro uno spostamento fatto lo stesso. Se non ha chiesto di farlo adesso («lo faccio domani, tu intanto dimmi
                      quanti sono», «…anzi no, lascia stare») sotto l'elenco non va niente: una chiamata pronta e' anche una promessa, e l'app la farebbe da sola.
Quali file sono sicuri lo segnano in_ordine.py e in_quale_cartella.py: una regola detta dall'utente, o due letture d'accordo. I dubbi restano dove sono, e si dicono. Si fa solo quello che «annulla» rimette com'era.
Se l'utente l'ha chiesto, e se vuole vederla prima, lo dice la_vuole_adesso.py. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import estranei, in_ordine, in_quale_cartella, la_vuole_adesso, nomi_da_esempio, pronti_file
from .quale_riga import liscio

# ---- e' proprio la cartella di cui parla?

_POSTI = {"desktop": r"desktop|scrivania|escritorio|schreibtisch|bureau|area de trabalho|ambiente de trabalho", "documenti": r"documenti|documents|dokumente|documentos", "download": r"downloads?|scaricati|descargas|telechargements|transferencias",
          "immagini": r"immagini|pictures|bilder|imagenes|imagens", "un altro disco": r"chiavett\w|pen ?drive|usb|usb-stick|hard ?disk|disco esterno|disco rigido|onedrive|dropbox|google drive|icloud|nas|memory stick"}
# «I documenti in Carte» sono dei file; «nei Documenti», «i download», «la cartella Documenti» un posto
_UN_POSTO = re.compile(r"(?:\b(?:sull?|sull[ao]|nell?|nell[ao]|nei|nelle|negli|in|dall?|dall[ao]|dai|dagli|al|alla|ai|on|from|to|into|onto|auf|im|vom|aus|sur|dans|en|em|no|na|do|cartell[ae]|folder|ordner|dossier|carpeta|pasta)(?: (?:il|la|i|le|lo|the|my|mio|mia|miei|meine?[mnr]?|dem|den|mon|mes|mis?|meus?|di|dei|del|cartella|stess\w))* "
                       r"|\b(?:il|i|the|my|la|mio|miei|del|dei|della) (?=desktop|scrivania|download|scaricati))(?:" + "|".join(f"(?P<p{i}>{r})" for i, r in enumerate(_POSTI.values())) + r")\b")
_NOMINATA = re.compile(rf"(?i)\b{in_ordine._CARTELLA}\s{{1,3}}(?:{in_ordine._CHIAMATA}\s{{1,3}})?(?:[«\"“„]\s*+(?P<a>[^\s»\"”“][^»\"”“\n]{{0,59}}?)\s*+[»\"”“]|(?P<b>{in_ordine._NOME}))|(?-i:\b(?P<c>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?) (?:folder|directory)\b)")
# «Nella cartella delle bollette, sul desktop»: non ha un nome con la maiuscola, ma non e' il Desktop. «La cartella e' un macello» parla di quella gia' detta.
_DESCRITTA = re.compile(r"\b(?:la|nella|quella|della|dalla|questa|mia|sua|nostra) cartell(?:a|ina) (?:(?:di|del|dell[ao]|dei|degli|delle|con|che si chiama|chiamata|per) ?'?)(?!(?:sul|nel|nei|file|lavoro mio)\b)(?P<x>\w{3,})")


_PEZZI = re.compile(r"[.;:!?,]\s|\s(?:e|ed|ma|però|pero|mentre|invece|and|but|while|und|aber|et|mais|y|pero|mas)\s")


def _nomi_uguali(a: str, b: str) -> bool:
    """«Esami» e «Esami dati»: il nome scritto senza maiuscole si legge a meta'."""
    return a == b or a.startswith(b + " ") or b.startswith(a + " ")


def _dette_nelle_frasi(scritto: str) -> tuple[list[str], set[str]]:
    """(le cartelle nominate, quelle nominate solo per dire di non toccarle)."""
    nominate, ferme = [], set()
    for pezzo in _PEZZI.split(scritto):
        dette = [liscio(" ".join((m["a"] or m["b"] or m["c"]).split()).strip(" .,'’")) for m in _NOMINATA.finditer(pezzo)]
        if in_ordine._TENERE.search(pezzo):
            ferme.update(dette)
        else:
            nominate += dette
    return nominate, ferme - set(nominate)


def ferme(chiesto) -> set[str]:
    """«La cartella Mercatino non toccarla»: non e' da dividere, e non ci si mette niente."""
    return _dette_nelle_frasi(" ".join(str(chiesto or "")[:6000].split()))[1]


def ne_nomina_un_altra(chiesto) -> bool:
    """«La cartella Lana che ho sul desktop», «nella cartella delle bollette»: il Desktop, da solo, non e' quella."""
    scritto = " ".join(str(chiesto or "")[:6000].split())
    verso = [liscio(r["in"]) for r in in_ordine.regole(chiesto)] + [liscio(n) for n in in_quale_cartella.nomi(chiesto)]
    da_dove = [n for n in [*_dette_nelle_frasi(scritto)[0], *map(liscio, in_ordine.posti(scritto))] if not any(_nomi_uguali(n, v) for v in verso) and not any(re.fullmatch(r, n) for r in _POSTI.values())]
    return bool(da_dove) or any(not any(m["x"].startswith(v[:5]) for v in verso) for m in _DESCRITTA.finditer(liscio(scritto).replace("’", "'")))


def quella_chiesta(chiesto, cartella: str, arrivi: list[str], aperta: str = "") -> bool:
    """Quella che si e' guardata e' la cartella da dividere, e le nuove vanno li' dentro (o nel posto che ha detto per tutte). aperta: la cartella aperta in Jack Code. Nel dubbio no: «la cartella Lana, sul desktop», e davanti c'e'
    il Desktop; «le cartelle nuove falle sul desktop», e davanti c'e' Download."""
    scritto = " ".join(str(chiesto or "")[:6000].split())
    parti = [liscio(p) for p in re.split(r"[\\/]+", str(cartella or "")) if p.strip()]
    if not parti:
        return False
    ultima, verso = parti[-1], [liscio(re.split(r"[\\/]", str(c).rstrip("/\\"))[-1]) for c in arrivi] + [liscio(r["in"]) for r in in_ordine.regole(chiesto)]
    fuori = {in_ordine._posto(chiesto, c.rstrip("/\\")) for c in arrivi}   # «in una cartella Foto sul desktop»: detto per una sola, delle altre non si sa
    if len(fuori) > 1:
        return False
    for c in {*arrivi, *(r["in"] for r in in_ordine.regole(chiesto))} if fuori != {""} else ():
        scritto = re.sub(rf"(?-i:{re.escape(c)})[»\"”]?\s*,?\s+(?:[\w'’]+\s+){{1,4}}?(?i:desktop|scrivania|documenti|documents|dokumente|documentos|downloads?|scaricati|immagini|pictures)\b", c, scritto)
    nominate, non_toccare = _dette_nelle_frasi(scritto)
    if ultima in non_toccare:   # «la cartella Mercatino non toccarla», ed e' li' dentro
        return False
    nominate += [liscio(n) for n in [*in_quale_cartella.nomi(scritto), *in_ordine.posti(scritto)]]
    piatto = liscio(scritto).replace("’", "'")
    posti = {k for m in _UN_POSTO.finditer(piatto) for i, k in enumerate(_POSTI) if m[f"p{i}"] and not any(_nomi_uguali(liscio(m[f"p{i}"]), v) for v in verso)}
    di_chi = {p: next((k for k, r in _POSTI.items() if re.fullmatch(r, p)), "") for p in parti}
    if posti - set(di_chi.values()):   # un posto che qui non c'entra: le cartelle nuove le vuole la'?
        return False
    da_dove = [n for n in nominate if not any(_nomi_uguali(n, v) for v in verso) and not any(re.fullmatch(r, n) for r in _POSTI.values())]
    if any(not any(_nomi_uguali(n, p) for p in parti) for n in da_dove):   # ne nomina un'altra
        return False
    if di_chi[ultima]:
        return di_chi[ultima] in posti and not da_dove and not any(not any(m["x"].startswith(v[:5]) for v in verso) for m in _DESCRITTA.finditer(piatto))
    sue = [p for p in re.findall(r"[^\W_]{3,}", ultima) if p not in ("cartella", "dei", "del", "della", "delle", "per", "the")]
    if sue and all(re.search(rf"(?<!\w){re.escape(p[:max(4, len(p) - 1)])}", piatto) for p in sue) or ultima in nominate:
        return True
    tutta = [liscio(p) for p in re.split(r"[\\/]+", str(aperta or "")) if p.strip()]
    return not da_dove and not posti and bool(tutta) and tutta[-len(parti):] == parti[-len(tutta):]   # «dividi le foto in Foto e i PDF in Carte», con quella cartella aperta


# ---- farlo subito

_CHE_PER = re.compile(rf"\b(?:{pronti_file._CHE_PER})\b", re.IGNORECASE)
_NEUTRE = frozenset("""un po mucchio sacco tanto tanta tanti tante tantissime tantissimi divers diverso diversa diversi diverse vari varie ciascuno ciascuna ciascun separato separata separati separate nuova nuove sottocartella sottocartelle rinfusa mescolate mescolati mischiate
mischiati for confusione caos casino casini macello disordine puoi potresti riesci riusciresti devi dovresti serve servirebbe piacerebbe ciao jack adesso subito ora poi computer pc telefono base alla dalla mia le lo per favore quante quanti hello please can could would like need have there are lots many
different one own them each year month every so by of on from mixed up mess thanks hi with""".split())


def _dice_solo_quello(chiesto, cartella: str) -> bool:
    """Quale cartella, che file, e «per anno»: nient'altro? «Le foto di Anna per anno», «solo quelle del 2024», «tranne…»: c'e' una cosa in piu'."""
    testo = liscio(str(chiesto or "")[:3000]).replace("’", "'")
    for p in sorted((liscio(p) for p in re.split(r"[\\/]+", str(cartella)) if p.strip()), key=len, reverse=True):   # «Da ordinare», «Mare 2024»: come si chiama la cartella non e' una richiesta
        testo = re.sub(rf"(?<!\w){re.escape(p)}(?!\w)", " ", testo)
    for r in (pronti_file._COSE, pronti_file._METTE, _CHE_PER):
        testo = r.sub(" ", testo)
    return not re.search(r"\d", testo) and all(p in in_ordine._VUOTE or p in _NEUTRE for p in re.findall(r"[^\W\d_]{3,}", testo))


def le_divide_il_pc(stato: dict, chiesto, cartella: str, file: list[str]) -> dict:
    """«Le foto in una cartella per ogni anno», «i download per tipo»: la data di una foto e il tipo di un file li legge il PC, e a un'AI non c'e' niente da chiedere. {"per", "file"}. {} = c'e' dell'altro, o non e' ancora il momento.
    Una ricevuta no: la data puo' essere scritta dentro, e il file scaricato ieri."""
    g = pronti_file.gruppi(chiesto)
    if not g or g.get("azione") or g["file"] is None or g["per"] in ("anno", "mese", "giorno") and g["file"] not in (["foto"], ["video"]) or "gruppi" in (stato.get("pronti_partiti") or ()) or {"sposta", "copia", "annulla"} & set(stato.get("fatto_ai_file") or ()):
        return {}
    tipi = next((set(e.split()) for r, e in in_ordine._TIPI if g["file"] and re.match(r, g["file"][0])), set())
    if sum(not tipi or f.rpartition(".")[2].lower() in tipi for f in file) < 2 or not _dice_solo_quello(chiesto, cartella) or not la_vuole_adesso.subito(stato, []):
        return {}
    return {"per": g["per"], "file": g["file"]} if quella_chiesta(chiesto, cartella, [], (stato.get("luogo_pc") or {}).get("cartella") or "") else {}


def per_gruppi(stato: dict) -> list[tuple[str, dict]]:
    """La chiamata che le divide, appena vista quella cartella (26/12/2026)."""
    nome, detti, esito = next(iter((stato.get("fatti_pc") or [])[-1:]), ("", "", ""))
    cartella, file = nomi_da_esempio.nell_elenco(esito) if nome == "pc_file_leggi" and '"elenca"' in str(detti) else ("", [])
    if not file or not (g := le_divide_il_pc(stato, la_vuole_adesso.le_sue_parole(stato), cartella, file)):
        return []
    stato["gruppi_adesso"] = True
    return [("pc_file_cambia", {k: v for k, v in {"azione": "sposta", "cartella": cartella, "file": g["file"], "per": g["per"]}.items() if v})]


def adesso(stato: dict) -> list[tuple[str, dict]]:
    """Gli spostamenti di cui non c'e' da dubitare, quelli che nessuno ha ancora fatto. [] = come prima, li decide l'AI."""
    if "pc_file_cambia" in str(stato.get("nomi_attivi") or "") and (gruppi := per_gruppi(stato)):
        return gruppi
    o = stato.get("in_ordine") or {}
    if not o.get("sicuri") or not o.get("con_regole") or "pc_file_cambia" not in str(stato.get("nomi_attivi") or ""):
        return []
    provati = o.setdefault("provati", [])
    mancano = in_ordine.fuori_posto(stato)[0]
    sicuri = {c: buoni for c, ff in mancano.items() if (buoni := [f for f in ff if f in o["sicuri"] and f not in provati])}
    quanti, incerti = sum(map(len, sicuri.values())), len([f for f in (o.get("dubbi") or {}) if f in o["file"]]) + sum(f not in o["sicuri"] for ff in mancano.values() for f in ff)
    if not quanti or quanti < incerti:   # ne ha capiti meno della meta': anche gli altri sono poco sicuri
        return []
    cartelle = list(dict.fromkeys(o["va_in"].values()))
    if not la_vuole_adesso.subito(stato, cartelle) or not quella_chiesta(o["chiesto"], o["cartella"], cartelle, (stato.get("luogo_pc") or {}).get("cartella") or ""):
        return []
    provati += [f for ff in sicuri.values() for f in ff]
    o["appena"] = True
    return [("pc_file_cambia", in_ordine.mossa(o["chiesto"], o["cartella"], c, ff)) for c, ff in sicuri.items()]


def _resta(o: dict) -> str:
    """Che cosa non si sposta, e perche'."""
    li = [f for f in o["file"] if f not in (o.get("dove") or {})]
    fermi, restano = [f for f in o.get("fermi") or () if f in li], [f for f in o.get("restano") or () if f in li]
    non_so, altri = {f: c for f, c in (o.get("dubbi") or {}).items() if f in li}, [f for f in o.get("fuori") or () if f in li]
    return ((f"\nNon si toccano, l'ha detto l'utente: {in_ordine._virgolette(fermi)}." if fermi else "") + (f"\nRestano dove sono, da quello che ha detto: {in_ordine._virgolette(restano)}." if restano else "")
            + (f"\nDi questi non ha detto niente, e restano dove sono: {in_ordine._virgolette(altri)}." if altri else "")
            + (f"\nDi questi non si capisce dove vanno: {'; '.join(f'«{f}»' + (f' ({' o '.join(c)})' if c else '') for f, c in list(non_so.items())[:12])}." if non_so else ""))


def nota(stato: dict) -> str:
    """Appena spostati dall'app: che cosa e' gia' fatto, e che cosa resta. "" = non se n'e' mosso nessuno, e l'esito lo dice da se'."""
    if stato.pop("gruppi_adesso", False):
        return ("(Controllo automatico di Jack, non dell'utente) I file li ha gia' divisi l'app, come ha chiesto l'utente: quante cartelle, e quali file in ognuna, e' scritto nell'esito qui sopra. Non spostarli di nuovo, e non fare altre cartelle.\n"
                "Se l'utente ha chiesto anche altro, fallo adesso. Se no rispondigli: quanti file ci sono in ogni cartella.") if stato.get("mosso_dei_file") else ""
    o = stato.get("in_ordine") or {}
    if not o.pop("appena", False):
        return ""
    dove, per = o.get("dove") or {}, {}
    for f in o.get("provati") or ():
        if f in dove:
            per.setdefault(o["va_in"].get(f, ""), []).append(f)
    if not per:
        return ""
    rimasti = [f for f in o["provati"] if f not in dove]
    incerti = {c: ff for c, tutti in in_ordine.fuori_posto(stato)[0].items() if (ff := [f for f in tutti if f not in o["provati"]])}
    tappe = stato.get("tappe") or {}
    return ("(Controllo automatico di Jack, non dell'utente) I file li ha gia' spostati l'app, come ha chiesto l'utente: " + ", ".join(f"{len(ff)} in «{c}»" for c, ff in per.items()) + ". Sono al loro posto: non spostarli di nuovo, e non fare altre cartelle per loro."
            + (f"\nQuesti non si sono spostati, e il motivo e' qui sopra: {in_ordine._virgolette(rimasti)}." if rimasti else "") + _resta(o)
            + ("\nDi questi l'app non e' sicura, e li ha lasciati li'. Se secondo te vanno bene cosi', spostali:\n" + "\n".join(in_ordine._chiamata(o["chiesto"], o["cartella"], c, ff) for c, ff in incerti.items()) if incerti else "")
            + ("\nChiudi la tappa" if tappe and tappe["ora"] < len(tappe["tutte"]) else "\nSe l'utente ha chiesto anche altro, fallo adesso. Se no rispondigli") + ": quanti file ci sono in ogni cartella, e quali sono rimasti fuori e perche'.")


# ---- «fammi vedere prima»

def o_la_fa_vedere(stato: dict, testo: str) -> str:
    """Quello che si scrive sotto l'elenco: le chiamate gia' pronte, o la divisione da mostrare e basta. "" = non ha chiesto di farlo adesso: risponde l'AI, come sempre (27/12/2026)."""
    if not testo and not stato.get("da_dividere"):
        return testo
    if la_vuole_adesso.lascia_stare(stato) or not la_vuole_adesso.aspetta(stato) and la_vuole_adesso.non_adesso(stato):
        stato.pop("da_dividere", None)   # e non e' «una cartella da dividere, dove non si e' mosso niente» (mai_spostati.py): se no all'AI si direbbe di spostarli
        return ""
    if not testo or not la_vuole_adesso.aspetta(stato):
        return testo
    o = stato.get("in_ordine") or {}
    per: dict[str, list[str]] = {}
    for f, c in (o.get("va_in") or {}).items():
        if f in o["file"]:
            per.setdefault(c, []).append(f)
    return ("\n\nCOME VERREBBE, da quello che ha detto l'utente. Ha detto che vuole vederla prima: non spostare niente, mostragli questa divisione e chiedigli se va bene.\n" + "\n".join(f"- {c}: {in_ordine._virgolette(ff)}" for c, ff in per.items())
            + _resta(o)) if per else ""


_LE_CARTELLE = re.compile(r"\b(?:spost|met+|port|trasfer|copi|mov|put)\w*\s(?:\w+\s){0,4}?(?:cartelle|folders)\b", re.I)


def _le_porta_via(stato: dict, a: dict) -> str:
    """Le cartelle appena riempite sono al loro posto: provando con un'AI vera (27/12/2026) aveva diviso tutto bene, e poi ha portato le cinque cartelle fuori da quella dell'utente."""
    o = stato.get("in_ordine") or {}
    file = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    nuove = {liscio(re.split(r"[\\/]", str(c).rstrip("/\\"))[-1]) for c in (o.get("dove") or {}).values()} | {liscio(re.split(r"[\\/]", str((o.get("va_in") or {}).get(f, "")).rstrip("/\\"))[-1]) for f in o.get("dove") or ()}
    nomi = [liscio(re.split(r"[\\/]", str(f or "").rstrip("/\\"))[-1]) for f in file]
    if a.get("azione") not in ("sposta", "cestina") or not nomi or not nomi[0] or not set(nomi) <= nuove - {""} or _LE_CARTELLE.search(estranei.intera(stato)):
        return ""
    return f"NON SPOSTATO: queste cartelle le ha appena riempite l'app, e stanno dove le vuole l'utente, dentro «{o['cartella']}». Non spostarle. Il lavoro sui file e' finito: rispondi all'utente quanti file ci sono in ogni cartella, e quali sono rimasti fuori."


_ANCHE_IL_RESTO = re.compile(r"\b(?:(?:tutto )?il resto|(?:tutti )?gli altri(?: file)?|(?:tutte )?le altre(?: cose)?|(?:quell[oi]|tutto quello) che (?:rest|avanz|riman)\w*|quelli rimasti|the rest|everything else|the other(?:s| files))\b[^.;\n]{0,60}\b(?:divi|ordin|per tipo|una cartella|sistem|smist|separ|raggrup|met+i|split|sort)")


def _quelli_non_detti(stato: dict, a: dict) -> str:
    """«Le foto in Foto, i PDF in Carte» l'ha gia' fatto l'app; poi l'AI chiede «una cartella per tipo», e gli appunti di cui nessuno aveva parlato finivano in una cartella nuova (1/1/2027). Una volta sola: ripetuta passa."""
    o = stato.get("in_ordine") or {}
    ultima = lambda p: liscio(re.split(r"[\\/]", str(p or "").rstrip("/\\"))[-1])  # noqa: E731
    if a.get("azione") != "sposta" or not a.get("per") or a.get("in") or not o.get("dove") or o.get("per_tipo_detto") or ultima(a.get("cartella")) not in ("", ultima(o.get("cartella"))) or _ANCHE_IL_RESTO.search(liscio(str(estranei.intera(stato) or "")[:4000])):
        return ""
    if not (rimasti := [f for f in (*(o.get("fuori") or ()), *(o.get("restano") or ()), *(o.get("fermi") or ())) if f in o["file"] and f not in o["dove"]]):
        return ""
    o["per_tipo_detto"] = True
    return (f"NON SPOSTATO: i file di cui ha parlato l'utente sono gia' al loro posto. Resterebbero {in_ordine._virgolette(rimasti)}, e di quelli non ha detto niente: lasciali dove sono, e diglielo. Se invece li vuole divisi anche loro, ripeti la stessa chiamata: questa volta passa.")


def ferma(stato: dict, a: dict) -> str:
    """«sposta», e l'utente voleva vederla prima, o ha detto di lasciar stare. Rifatta uguale passa. "" = si puo'."""
    if no := _le_porta_via(stato, a) or _quelli_non_detti(stato, a):
        return no
    if not la_vuole_adesso.aspetta(stato):
        return ""
    firma = json.dumps([a.get("file"), a.get("cartella"), a.get("in"), a.get("per")], ensure_ascii=False, default=str)[:600]
    if firma in stato.setdefault("prima_da_vedere", set()):
        return ""
    stato["prima_da_vedere"].add(firma)
    if la_vuole_adesso.lascia_stare(stato):   # «…anzi no, lascia stare», «ok grazie, ci penso»: un controllo che dice «fallo adesso» non conta piu' di lui (27/12/2026)
        return ("NON SPOSTATO: l'utente ha detto di lasciar stare, o che ci deve pensare. Non spostare niente, e nella risposta digli che e' rimasto tutto com'era. Se invece questo spostamento te l'ha chiesto proprio adesso, "
                "ripeti la stessa chiamata: questa volta passa.")
    return "NON SPOSTATO: l'utente ha detto che vuole vedere prima come verrebbe, e poi decide lui. Non spostare niente: scrivigli nella risposta quali cartelle faresti e che cosa ci va in ognuna, e chiedigli se va bene."
