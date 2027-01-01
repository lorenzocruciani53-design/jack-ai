"""«Quanto vive un criceto», «quanto pesa un elefante», «quanto dura la gestazione di un gatto» (1/1/2027): valori tipici, senza AI. Un animale che non c'e' o una cosa che non si sa restano all'AI."""
from __future__ import annotations

import re

# nome: (vita, gestazione o cova, peso, altezza o lunghezza, velocita', denti); "" = non si dice
_CHI = {
    "cane": ("10-13 anni; quelli piccoli anche 15 o 16", "circa 63 giorni", "", "", "", "42 denti; i cuccioli 28, da latte"),
    "gatto": ("12-18 anni, di più se sta in casa", "circa 63-65 giorni", "di solito 3-5 kg", "", "circa 45 km/h, per pochi secondi", "30 denti; i gattini 26, da latte"),
    "coniglio": ("8-12 anni", "circa 31 giorni", "", "", "", "28 denti, che crescono sempre"),
    "criceto": ("2-3 anni", "16-18 giorni", "", "", "", ""),
    "porcellino d'india": ("5-8 anni", "circa 2 mesi", "circa 1 kg", "", "", "20 denti, che crescono sempre"),
    "furetto": ("6-10 anni", "circa 42 giorni", "", "", "", ""),
    "topo": ("1-2 anni", "circa 20 giorni", "", "", "", ""),
    "canarino": ("8-10 anni", "le uova si schiudono in 13-14 giorni", "", "", "", ""),
    "pesce rosso": ("10-20 anni, se ha spazio e acqua filtrata", "", "", "", "", ""),
    "cavallo": ("25-30 anni", "circa 11 mesi", "di solito 400-600 kg", "", "al galoppo 45-50 km/h; quelli da corsa arrivano a 70", "36-44 denti"),
    "asino": ("25-35 anni", "circa 12 mesi", "", "", "", ""),
    "mucca": ("in natura fino a 20 anni", "circa 9 mesi", "di solito 500-700 kg", "", "", "32 denti"),
    "maiale": ("15-20 anni", "circa 114 giorni: 3 mesi, 3 settimane e 3 giorni", "", "", "", "44 denti"),
    "pecora": ("10-12 anni", "circa 5 mesi", "", "", "", "32 denti"),
    "capra": ("15-18 anni", "circa 5 mesi", "", "", "", "32 denti"),
    "gallina": ("5-8 anni", "le uova si schiudono in 21 giorni", "di solito 2-3 kg", "", "", "nessun dente"),
    "elefante": ("60-70 anni", "circa 22 mesi, la più lunga tra i mammiferi", "quello africano 4-6 tonnellate, quello asiatico 3-5", "3-3,5 metri alla spalla quello africano", "fino a 25-40 km/h", ""),
    "giraffa": ("20-25 anni", "circa 15 mesi", "800-1.200 kg", "4,5-5,5 metri", "fino a 55-60 km/h", "32 denti"),
    "leone": ("10-14 anni in natura, 20 e più in uno zoo", "circa 110 giorni", "il maschio 160-220 kg, la femmina 120-160", "", "fino a 70-80 km/h, per poco", "30 denti"),
    "tigre": ("10-15 anni in natura, circa 20 in uno zoo", "circa 3 mesi e mezzo", "da 100 a 260 kg, secondo il tipo", "", "fino a 50-65 km/h", "30 denti"),
    "ghepardo": ("10-12 anni", "circa 3 mesi", "35-65 kg", "", "100-110 km/h, per pochi secondi: è il più veloce sulla terra", "30 denti"),
    "lupo": ("6-8 anni in natura, fino a 15 in cattività", "circa 63 giorni", "in Italia 25-40 kg", "", "fino a 50-60 km/h", "42 denti"),
    "orso bruno": ("20-30 anni", "", "100-300 kg, di più in Alaska", "", "fino a 50 km/h: non si scappa correndo", "42 denti"),
    "orso polare": ("20-25 anni", "", "il maschio 400-600 kg, la femmina 150-300", "", "fino a 40 km/h", "42 denti"),
    "ippopotamo": ("40-50 anni", "circa 8 mesi", "1,5-3 tonnellate", "", "a terra fino a 30 km/h", ""),
    "rinoceronte": ("40-50 anni", "circa 16 mesi", "quello bianco 1,5-2,5 tonnellate", "", "fino a 50 km/h", ""),
    "balenottera azzurra": ("80-90 anni", "circa 11 mesi", "100-150 tonnellate: è l'animale più grande mai vissuto", "24-30 metri di lunghezza", "", "nessun dente: ha i fanoni"),
    "delfino": ("30-50 anni", "circa 12 mesi", "", "2-4 metri di lunghezza", "fino a 35 km/h", ""),
    "canguro": ("10-20 anni", "circa 33 giorni; poi il piccolo resta nel marsupio per mesi", "quello rosso fino a 85-90 kg", "", "fino a 60-70 km/h", ""),
    "panda": ("circa 20 anni in natura, 30 in uno zoo", "3-5 mesi", "80-120 kg", "", "", "42 denti"),
    "gorilla": ("35-40 anni", "circa 8 mesi e mezzo", "il maschio 140-200 kg, la femmina 70-100", "", "", "32 denti"),
    "struzzo": ("40-50 anni", "le uova si schiudono in circa 42 giorni", "100-150 kg", "2-2,7 metri", "fino a 70 km/h: è l'uccello più veloce a terra", "nessun dente"),
    "falco pellegrino": ("circa 15 anni", "", "", "", "oltre 300 km/h in picchiata: è l'animale più veloce", "nessun dente"),
    "lepre": ("3-5 anni in natura", "circa 42 giorni", "3-5 kg", "", "fino a 70 km/h", "28 denti"),
    "cinghiale": ("circa 10 anni", "circa 4 mesi", "di solito 50-100 kg, i maschi grandi di più", "", "fino a 40 km/h", "44 denti"),
    "volpe": ("3-5 anni in natura", "circa 52 giorni", "4-10 kg", "", "fino a 50 km/h", "42 denti"),
    "riccio": ("3-7 anni", "circa 35 giorni", "400-1.200 g", "", "", ""),
    "farfalla": ("quasi sempre 2-4 settimane", "", "", "", "", ""),
    "mosca": ("2-4 settimane", "", "", "", "", ""),
    "zanzara": ("la femmina 2-4 settimane, il maschio circa una", "", "", "", "", ""),
    "ape": ("un'operaia circa 6 settimane d'estate, qualche mese d'inverno; la regina 2-5 anni", "", "", "", "", ""),
}
_UGUALI = {"cavia": "porcellino d'india", "cagna": "cane", "cagnolina": "cane", "gatta": "gatto", "cavalla": "cavallo", "coniglia": "coniglio", "leonessa": "leone", "lupa": "lupo", "scrofa": "maiale", "vacca": "mucca", "balena azzurra": "balenottera azzurra", "orso": "orso bruno",
           "orso bianco": "orso polare", "panda gigante": "panda", "elefantessa": "elefante", "elefante africano": "elefante", "falco": "falco pellegrino", "elefanti": "elefante", "gatti": "gatto", "cani": "cane", "criceti": "criceto", "conigli": "coniglio", "cavalli": "cavallo", "farfalle": "farfalla", "mosche": "mosca",
           "zanzare": "zanzara", "api": "ape", "galline": "gallina", "giraffe": "giraffa", "canarini": "canarino"}
_X = r"(?:(?:un|uno|una|il|lo|la|i|gli|le) |un'|l')([a-z' ]{3,20})"
_DI = r"(?:di (?:un |uno |una |un')?|del |dello |della |dell'|dei |degli |delle |un |uno |una |il |lo |la |l'|un')?([a-z' ]{3,20})"
_MISURA = re.compile(r"(?:\d[\d.,]*(?:-\d[\d.,]*)?(?: e mezzo)?|oltre \d+) ?(?:anni|settimane|mesi(?: e mezzo)?|giorni|kg|g|tonnellate|metri|km/h|denti)\b")
_SA = (
    (0, re.compile(rf"(?:quant[oi](?: tempo| anni)?|fino a quanti anni) (?:vivono|vive|campano|campa|puo vivere|possono vivere)(?: in media| di solito| al massimo)? {_X}|(?:durata|aspettativa) (?:media )?(?:di|della) vita {_DI}|quanto dura la vita {_DI}"), "vive"),
    (1, re.compile(rf"(?:quant[oi] (?:dura|tempo dura|giorni dura|mesi dura) (?:la )?)?(?:gestazione|gravidanza|cova) {_DI}|quant[oi] (?:tempo |mesi |giorni )?(?:dura|resta|e) (?:la gravidanza|incinta|gravida) {_X}"), ""),
    (2, re.compile(rf"(?:quanto|quanti chili|quanti kg) (?:pesa|pesano|puo pesare)(?: in media| di solito)? {_X}|(?:il )?peso {_DI}"), "pesa"),
    (3, re.compile(rf"quant[oai] (?:e alt[oa]|sono alt[ie]|e lung[oa]|e grande|misura)(?: in media| di solito)? {_X}|(?:l')?altezza {_DI}"), ""),
    (4, re.compile(rf"(?:quanto (?:corre|e veloce|veloce va|va veloce|puo correre|corre veloce)|a (?:che|quale|quanta) velocita (?:corre|va|arriva|puo arrivare))(?: al massimo| in media)? {_X}|(?:la )?velocita(?: massima)? {_DI}"), ""),
    (5, re.compile(rf"quanti denti (?:ha|hanno|ci sono in bocca a) {_X}|(?:i )?denti {_DI}"), "ha"),
)


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 10 <= len(testo) <= 80 or "\n" in testo:
        return ""
    t = " ".join(testo.replace("’", "'").lower().translate(str.maketrans("àèéìòù", "aeeiou")).replace("e'", "e").split()).strip(" ?!.")
    for quale, forma, dice in _SA:
        if m := forma.fullmatch(t):
            chi = next(g for g in m.groups() if g).strip()
            detto = (_CHI.get(_UGUALI.get(chi, chi)) or ("",) * 6)[quale]
            if not detto:
                return ""
            if quale == 5 and detto.startswith("nessun"):
                return f"**Nessuno**{detto.removeprefix('nessun dente')}."
            detto = _MISURA.sub(lambda m: f"**{m[0]}**", detto, count=1)
            detto = f"{dice} {detto}" if dice and detto.startswith("**") else detto
            k = 2 if detto.startswith("**") else 0
            return detto[:k] + detto[k].upper() + detto[k + 1:] + "."
    return ""
