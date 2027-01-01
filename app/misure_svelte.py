"""Schermi, fogli, campi da gioco, scarpe e anelli, pendenze, corrente, tredicesima e paga oraria (1/1/2027).

Una formula o una misura ufficiale per volta, e quello che non e' preciso (scarpe, distanza dalla tv) lo dice. Un numero o una parola di troppo: si tace."""
from __future__ import annotations

import math
import re

from .conti_detti import cifre, scritto
from .formule_svelte import _N, _num, _soldi

_Q = r"(?:(?:quanto|quanti|quante|qual è|quali sono|che|dimmi|calcola)(?: (?:è|sono|misura|misurano|fa|ha|vale))? )?(?:la |il |le |i |l'|lo )?"


def _circa(v: float, d: int = 1, unita: str = "") -> str:
    return ("" if abs(v - round(v, d)) < 1e-9 else "circa ") + f"**{scritto(round(v, d))}{unita}**"


_SCHERMI = {"720p": ("HD", 1280, 720), "1080p": ("Full HD", 1920, 1080), "full hd": ("Full HD", 1920, 1080), "1440p": ("QHD (2K)", 2560, 1440), "qhd": ("QHD (2K)", 2560, 1440), "2k": ("QHD (2K)", 2560, 1440), "4k": ("4K (Ultra HD)", 3840, 2160), "2160p": ("4K (Ultra HD)", 3840, 2160), "8k": ("8K", 7680, 4320)}


def _schermi(t: str) -> str:
    nomi = "|".join(sorted(_SCHERMI, key=len, reverse=True))
    if m := re.fullmatch(rf"(?i)(?:(?:quanti pixel|che risoluzione|quant[oi]) (?:è|sono|ha|fa) |risoluzione |pixel )(?:il |lo |un |del |di |dello |lo schermo |uno schermo )*({nomi})(?: in pixel)?|({nomi}) (?:quanti pixel(?: (?:è|sono|ha))?|(?:in )?pixel|che risoluzione è|risoluzione)", t):
        nome, w, h = _SCHERMI[(m[1] or m[2]).lower()]
        return f"{nome}: **{scritto(w).replace('.', '')} × {scritto(h).replace('.', '')} pixel**, circa {scritto(round(w * h / 1e6, 1))} milioni."
    if m := re.fullmatch(rf"(?i)(?:(?:(?:a )?che distanza|quanto lontano) (?:da (?:una |un )?(?:tv|tele|televisore|schermo)(?: da| di)? )?|distanza (?:da |per )?(?:una |un |la )?(?:tv |tele |televisore |schermo )?(?:da |di )?)(\d{{2,3}})(?: pollici|''|\")|(?:(?:una |un )?(?:tv|tele|televisore|schermo) (?:da |di )?)?(\d{{2,3}})(?: pollici|''|\") (?:a )?(?:che|quale) distanza(?: (?:guardarl[ao]|mettermi|vederl[ao]|sedersi|la guardo))?", t):
        cm = int(m[1] or m[2]) * 2.54
        return f"Fra **{scritto(round(cm * 1.2 / 100, 1))} e {scritto(round(cm * 1.6 / 100, 1))} metri**: da 1,2 a 1,6 volte la diagonale ({scritto(round(cm))} cm). Con un film in 4K puoi stare più vicino, con la tv normale è meglio più lontano." if 19 <= cm / 2.54 <= 120 else ""
    if m := re.fullmatch(rf"(?i)(?:{_Q}(?:dimensioni|misure|larghezza|quanto è (?:larg[oa]|grande)) (?:di |della |del |in cm (?:di )?)?)?(?:una |un |la |il )?(?:tv|tele|televisore|schermo|monitor)? ?(?:da |di )?(\d{{2,3}})(?: pollici|''|\")(?: (dimensioni|misure|larghezza|quanto è (?:larg[oa]|grande)|quanti cm è larg[oa])(?: in (?:cm|centimetri))?)?", t):
        if not (m[2] or re.search(r"(?i)dimensioni|misure|larghezza|quanto è", t)) or not 10 <= (p := int(m[1])) <= 120:
            return ""
        cm = p * 2.54
        return f"Uno schermo da {p} pollici in 16:9 è largo circa **{scritto(round(cm * 16 / math.hypot(16, 9)))} cm** e alto **{scritto(round(cm * 9 / math.hypot(16, 9)))} cm**. I {p} pollici sono la diagonale ({scritto(round(cm, 1))} cm); la cornice è in più."
    if m := re.fullmatch(rf"(?i)(?:quanti pixel (?:sono|servono per|è) )?{_N} ?(?:x|per) ?{_N} ?(cm|mm) (?:a|in) (\d{{2,4}}) ?dpi(?: (?:in |quanti )?pixel(?: (?:sono|servono))?)?", t):
        k = float(m[4]) / (2.54 if m[3].lower() == "cm" else 25.4)
        return f"**{round(_num(m[1]) * k)} × {round(_num(m[2]) * k)} pixel**." if int(m[4]) else ""
    return ""


_FOGLI = {"a": (841, 1189), "b": (1000, 1414)}


def _fogli(t: str) -> str:
    m = re.fullmatch(rf"(?i){_Q}(?:dimension[ei]|misur[ae]|format[oi]|grandezza|quanto (?:misura|è grande))? ?(?:di |del |un |in cm (?:di )?)*(?:un )?(?:foglio |formato |carta )?([ab])(\d)(?: (?:in (cm|centimetri|mm|millimetri|pixel|pollici)|dimensioni|misure|quanto misura|quanto è grande))?", t)
    if not m or not re.search(r"(?i)dimension|misur|format|grand|in (?:cm|mm|cent|mill)", t) or m[3] and m[3].lower() in ("pixel", "pollici"):
        return ""
    w, h = _FOGLI[m[1].lower()]
    for _ in range(int(m[2])):
        w, h = h // 2, w
    return f"Un foglio {m[1].upper()}{m[2]} misura **{scritto(w / 10)} × {scritto(h / 10)} cm**."


_CAMPI = (
    (r"calcio", "Un campo da calcio è lungo **da 90 a 120 metri** e largo da 45 a 90. Per le partite internazionali: da 100 a 110 per 64-75; la misura più comune è **105 × 68**."),
    (r"(?:basket|pallacanestro)", "Un campo da basket misura **28 × 15 metri**, e il canestro sta a 3,05 metri."), (r"pallavolo|volley", "Un campo da pallavolo misura **18 × 9 metri**. La rete è a 2,43 metri per gli uomini e 2,24 per le donne."),
    (r"tennis", "Un campo da tennis è lungo **23,77 metri** e largo **8,23** nel singolo, **10,97** nel doppio. La rete al centro è alta 91,4 cm."), (r"padel", "Un campo da padel misura **20 × 10 metri**."), (r"calcetto|calcio a (?:5|cinque)", "Un campo da calcio a 5 è lungo **da 25 a 42 metri** e largo da 16 a 25; per le partite internazionali da 38 a 42 per 20-25."),
)


def _campi(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:quanto (?:è|misura)(?: (?:lungo|largo|grande))?|(?:quali sono le )?(?:dimensioni|misure)(?: di| del)?|lunghezza(?: di| del)?) (?:un |il )?campo (?:da |di )?(.{5,16})", t)
    return next((d for c, d in _CAMPI if m and re.fullmatch(f"(?i){c}", m[1])), "")


def _addosso(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:ho il |il |un )?piede (?:di |lungo |da )?{_N} ?cm,? (?:che|quale) (?:numero|misura|taglia)(?: (?:di scarpe|di scarpa|porto|ho|è|prendo))*|(?:che )?numero di scarp[ea] (?:per |con )?(?:un )?(?:piede (?:di |da )?)?{_N} ?cm)", t):
        cm = _num(m[1] or m[2])
        n = (cm + 1.5) * 1.5
        return f"Circa il **{scritto(round(n * 2) / 2)}** (numero europeo). Cambia un po' da marca a marca: conta la tabella di quella scarpa." if 10 <= cm <= 33 else ""
    if m := re.fullmatch(r"(?i)(?:numero (?:di )?scarp[ea] |scarpe |scarpa |numero )?(?:eu )?(\d{2})(?:[,.]5)? (?:di scarpe )?(?:quanti (?:cm|centimetri) (?:è|sono)|in (?:cm|centimetri))", t):
        n = int(m[1])
        return f"Circa **{scritto(round(n / 1.5 - 1.5, 1))} cm** di piede per il numero {n} europeo. Cambia un po' da marca a marca." if 16 <= n <= 50 and re.search(r"(?i)scarp|numero", t) else ""
    if m := re.fullmatch(rf"(?i)(?:misura |taglia |numero )(?:di |dell')?(?:un )?anello (?:con |di )?(?:(diametro|circonferenza) )?(?:interno )?(?:di |da )?{_N} ?mm|anello (?:con |di )?(?:(diametro|circonferenza) )?(?:di |da )?{_N} ?mm (?:che|quale) (?:misura|taglia|numero)(?: è)?", t):
        v, cosa = _num(m[2] or m[4]), (m[1] or m[3] or ("diametro" if _num(m[2] or m[4]) < 27 else "circonferenza")).lower()
        giro = v * math.pi if cosa == "diametro" else v
        return f"Circa la **{round(giro - 40)}** italiana: la circonferenza interna è {scritto(round(giro, 1))} mm, e la misura italiana è quella meno 40." if 41 <= giro <= 75 else ""
    if m := re.fullmatch(r"(?i)(?:(?:qual è (?:il |la )(?:mio |mia )?)?(?:battit[oi]|frequenza(?: cardiaca)?|battiti|pulsazioni|fc) (?:cardiac[oi] )?(?:massim[oaie]|max))(?: (?:a|per|con|di))? (\d{2})(?: anni)?", t):
        e = int(m[1])
        return f"Circa **{220 - e} battiti al minuto** (220 meno l'età). È una media: quello vero può essere 10-12 battiti sopra o sotto." if 10 <= e <= 95 else ""
    return ""


def _pendenze(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:pendenza |salita |una pendenza |una salita )?(?:del(?:l')? ?|di )?{_N} ?% (?:di pendenza )?(?:quanti gradi (?:è|sono)|quanti gradi|in gradi)|quanti gradi (?:è|sono|ha) (?:una |la )?(?:pendenza |salita )(?:del(?:l')? ?|di )?{_N} ?%", t):
        p = _num(m[1] or m[2])
        return f"{_circa(math.degrees(math.atan(p / 100)), 1, " gradi")}: ogni 100 metri in piano si sale di {scritto(p)}.".replace("circa", "Circa", 1)
    if m := re.fullmatch(rf"(?i)(?:(?:pendenza |salita )?(?:di )?{_N} ?(?:gradi|°) (?:di pendenza )?in (?:percentuale|%)|(?:che |quale )pendenza (?:è|sono|ha) {_N} ?(?:gradi|°))", t):
        g = _num(m[1] or m[2])
        return f"{_circa(math.tan(math.radians(g)) * 100, 1, "%")}: ogni 100 metri in piano si sale di {scritto(round(math.tan(math.radians(g)) * 100, 1))}.".replace("circa", "Circa", 1) if 0 < g < 85 else ""
    return ""


def _corrente(t: str) -> str:
    """Watt per ore per prezzo: senza il prezzo si danno solo i kWh."""
    prezzo = rf"(?:,? (?:a|con|se (?:la corrente|il kwh) costa|costo|prezzo) (?:€ ?)?{_N}(?: ?(?:€|euro|cent(?:esimi)?))?(?: (?:al|a|per|il) kwh)?)?"
    m = re.fullmatch(rf"(?i)(?:quanto (costa|consuma|spendo|pago)(?: (?:tenere acces[oa]|usare|tenere|a tenere acces[oa]|far andare))? )(?:(?:un |una |il |la |lo |l')?[a-zà-ù' ]{{3,28}}? )?(?:da |di )?{_N} ?(watt|w|kw)(?: acces[oa])?(?: (?:per )?{_N} or[ae](?: (al giorno))?)?(?: (?:per |in )?(un mese|un anno|\d{{1,3}} giorni))?{prezzo}", t)
    if not m:
        return ""
    kw = _num(m[2]) / (1 if m[3].lower() == "kw" else 1000)
    if re.search(r"(?i)\b(?:auto|macchina|moto\w*|scooter|bollo|tassa|passaggio|assicurazione|impianto|fotovoltaic\w*|pannell\w+|contatore|contratto|batteri\w+|accumulo|colonnina|wallbox)\b", t) or not m[4] and m[1].lower() != "consuma" and not re.search(r"(?i)acces[oa]|usare|far andare", t):
        return ""   # «quanto costa il bollo di un'auto da 85 kW», «quanto costa una stufa da 2000 watt»: il prezzo della cosa
    if m[6] and not m[5] or not m[4] and m[6]:   # un mese, ma quante ore al giorno?
        return ""
    ore = _num(m[4]) if m[4] else 1
    giorni = {"un mese": 30, "un anno": 365}.get((m[6] or "").lower()) or (int(m[6].split()[0]) if m[6] else 1)
    k = kw * ore * giorni
    quanto = ("ogni ora che è acceso" if not m[4] else f"{scritto(ore)} or{'a' if ore == 1 else 'e'}" + (" al giorno" if m[5] else "") + (f" per {giorni} giorni" if m[6] else ""))
    if m[7]:
        p = _num(m[7]) / (100 if "cent" in t.lower() else 1)
        return f"**{_soldi(k * p)}**: {scritto(round(k, 3))} kWh ({quanto}) per {_soldi(p)}." if p < 2 else ""
    return f"**{scritto(round(k, 3))} kWh** {quanto}. Con la corrente a 0,25 € al kWh sono {_soldi(k * .25)}; il tuo prezzo è scritto in bolletta." if 0 < k < 1e6 else ""


def _paga(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:quanto (?:è|prendo di|mi spetta di) )?(?:la )?tredicesima (?:con |per |di |su )?(\d{{1,2}}) mesi(?: (?:lavorati|di lavoro))?(?: (?:con |e |su )?(?:uno |lo )?(?:stipendio )?(?:di |da )?(?:€ ?)?{_N}(?: ?(?:€|euro))?)?(?: (?:lordi|al mese|lordi al mese))*", t):
        n = int(m[1])
        if not 1 <= n <= 12 or not m[2]:
            return ""
        return f"**{_soldi(_num(m[2]) * n / 12)} lordi**: un dodicesimo dello stipendio per ogni mese lavorato, {n} su 12. Il netto è più basso, perché sulla tredicesima non ci sono le detrazioni."
    if m := re.fullmatch(rf"(?i)(?:quanto (?:è|prendo) (?:la |di )?)?(?:paga|tariffa|stipendio) orari[ao] (?:con |di |per |se prendo )?(?:€ ?)?{_N}(?: ?(?:€|euro))? al mese(?: (?:per|e|con|a|lavorando))? {_N} ore (?:a |alla |la |di )?settiman\w+", t):
        mese, ore = _num(m[1]), _num(m[2])
        return f"Circa **{_soldi(mese / (ore * 52 / 12))} all'ora**: {scritto(ore)} ore a settimana sono circa {scritto(round(ore * 52 / 12, 1))} ore al mese." if 0 < ore <= 80 else ""
    if m := re.fullmatch(rf"(?i)(?:quanto (?:guadagno|prendo)(?: al mese)? (?:a |con |se prendo )?)(?:€ ?)?{_N}(?: ?(?:€|euro))? (?:l'|all'|a l')ora (?:per |e |lavorando |x )?{_N} ore (?:a |alla |la )?settimana(?: al mese)?", t):
        p, ore = _num(m[1]), _num(m[2])
        return f"**{_soldi(p * ore)} a settimana**, circa **{_soldi(round(p * ore * 52 / 12))} al mese** (un mese sono 4,33 settimane)." if 0 < ore <= 80 else ""
    return ""


def _pavimenti(t: str) -> str:
    m = re.fullmatch(rf"(?i)(?:quant[oaie] )?(?:parquet|laminato|moquette|gres|pavimento|piastrelle|mattonelle|rivestimento|carta adesiva) (?:mi )?(?:serve |servono |compro |ci vuole |ci vogliono )?per {_N} ?(?:mq|m2|m²|metri quadr\w+) (?:con (?:il )?|più (?:il )?|e )(\d{{1,2}}) ?% (?:di |in più per )?(?:sfrido|scarto|in più|tagli)", t)
    return f"**{scritto(round(_num(m[1]) * (1 + int(m[2]) / 100), 2))} metri quadri**: {scritto(_num(m[1]))} più il {m[2]}% per i tagli. Poi si arrotonda alle confezioni intere." if m else ""


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 130 or "\n" in testo.strip() or not re.search(r"\d|campo|k\b|hd\b", testo):
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    try:
        for frase in dict.fromkeys((t, cifre(t))):
            for prova in (_schermi, _fogli, _campi, _addosso, _pendenze, _corrente, _paga, _pavimenti):
                if detto := prova(frase):
                    return detto
    except (ValueError, OverflowError, ZeroDivisionError):
        pass
    return ""
