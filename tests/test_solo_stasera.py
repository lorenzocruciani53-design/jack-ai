"""«Che film danno stasera?»: nella risposta restano gli orari dalle 18 in poi, qualunque forma abbiano (28/12/2026). Le forme sono quelle di 32 risposte di un'AI vera; film e cinema sono inventati."""
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
from app import config  # noqa: E402

for _n in [n for n in dir(config) if n.isupper() and ("KEY" in n or n.startswith("SUPABASE"))]:
    if isinstance(getattr(config, _n), str):
        setattr(config, _n, "")
from app import solo_stasera as T  # noqa: E402

ok = tot = 0


def ver(cosa, nome, extra=""):
    global ok, tot
    tot += 1
    ok += bool(cosa)
    print("ok  " if cosa else "FAIL", nome, "" if cosa else f"\n     {extra!r}"[:900])


def st(q, prima=()):
    return {"chiesto": q, "user_message": q, "messages": [{"role": "user", "content": q}], "sul_pc": True, "detti_prima": list(prima)}


Q, ALTRI = "che film danno stasera su cinemaverdolini.test?", "\n\nGli altri ci sono solo di pomeriggio."
CAMBIA = [
    ("una fila", "- **Il faro** — 11:10, 13:30, 17:20, 20:30, 22:45", "- **Il faro** — 20:30, 22:45"),
    ("con la «e»", "- **Il faro**: 14:10, 20:00 e 22:30", "- **Il faro**: 20:00 e 22:30"),
    ("in una frase", "Il faro è alle 17:45 e alle 20:15, in sala 3.", "Il faro è alle 20:15, in sala 3."),
    ("i film solo di pomeriggio escono, prima della domanda", "Stasera:\n\n- **Il faro** — 15:30\n- **La luna** — 14:30, 19:20, 21:30 italiano\n- **Il pozzo** — 12:15 versione originale; 14:00, 16:00 italiano\n\nVuoi che prenoti?",
     f"Stasera:\n\n- **La luna** — 19:20, 21:30 italiano{ALTRI}\n\nVuoi che prenoti?"),
    ("con le note fra parentesi", "- Il faro — 12:15 (versione originale), 14:00, 20:15 (3D), 22:00 (italiano)", "- Il faro — 20:15 (3D), 22:00 (italiano)"),
    ("con la lingua dopo ogni ora", "**Il faro** (2h 45min)\n- 17:20 IT, 18:40 IT, 20:40 VOS, 22:20 IT\n\n**La luna**\n- 17:30 IT (IMAX), 19:30 IT", "**Il faro** (2h 45min)\n- 18:40 IT, 20:40 VOS, 22:20 IT\n\n**La luna**\n- 19:30 IT"),
    ("la sezione del pomeriggio", "**Pomeriggio**\n\n- Il faro: 14:10, 16:30\n- La luna: 15:00\n\n**Sera**\n\n- Il faro: 20:00, 22:30", f"**Sera**\n\n- Il faro: 20:00, 22:30{ALTRI}"),
    ("la sezione col cancelletto", "## Pomeriggio\n\nEcco:\n\n- Il faro: 14:10\n\n## Sera\n\n- Il faro: 20:00", f"## Sera\n\n- Il faro: 20:00{ALTRI}"),
    ("dentro una voce", "- **Il faro**\n  - 14:10, 16:30\n  - 3D: 20:00\n- **La luna**\n  - 15:00", f"- **Il faro**\n  - 3D: 20:00{ALTRI}"),
    ("sotto la voce, senza trattino", "- **Il faro**\n  Orari: 14:10, 16:30\n- **La luna**\n  Orari: 15:00, 21:00", f"- **La luna**\n  Orari: 21:00{ALTRI}"),
    ("titolo in una riga e orari sotto", "**IL FARO** — Azione, 150 minuti  \n13:30, 17:20, 19:00, 21:20 (e 15:50 versione originale con sottotitoli)\n\n**LA LUNA** — Animazione  \n11:10, 13:40, 17:30\n\n**IL POZZO**  \n23:40\n\nI prezzi non ci sono.",
     f"**IL FARO** — Azione, 150 minuti  \n19:00, 21:20\n\n**IL POZZO**  \n23:40\n\nI prezzi non ci sono.{ALTRI}"),
    ("una tabella", "| Film | Orari |\n|---|---|\n| Il faro | 14:10, 20:30 |\n| La luna | 15:00, 17:00 |", f"| Film | Orari |\n|---|---|\n| Il faro | 20:30 |{ALTRI}"),
    ("una tabella col punto, i trattini e il grassetto", "| Film | Orari | Durata |\n|---|---|---|\n| **Il faro** | 12.00 – 15.20 – **19.00** – **22.15** | 151' |\n| **La luna** | **14.00 – 16.30** | 109' |\n| Il pozzo | 14.20 | 91' |",
     f"| Film | Orari | Durata |\n|---|---|---|\n| **Il faro** | 19.00, 22.15 | 151' |{ALTRI}"),
    ("la nota in un'altra casella", "| Il faro | 19:00 e 21:20 | Versione originale con sottotitoli anche alle 15:50 |", "| Il faro | 19:00 e 21:20 | — |"),
    ("la nota in un'altra frase", "- **Il faro** — Commedia. Orari: 15:30, 18:10, 20:20. Versione originale con sottotitoli: 12:00.", "- **Il faro** — Commedia. Orari: 18:10, 20:20."),
    ("la nota fra parentesi", "- **Il faro**: Multisala Verdolini 19:00 21:20 (in lingua originale sottotitolata anche alle 15:50)", "- **Il faro**: Multisala Verdolini 19:00 21:20"),
    ("un cinema dopo l'altro", "- **Il faro** — Star City, Lecce: 16:30, 19:00; Cinema Aurora, Monghi: 15:30; Multisala Verdolini: 21:00", "- **Il faro** — Star City, Lecce: 19:00; Multisala Verdolini: 21:00"),
    ("il primo cinema solo di pomeriggio", "- **Il faro** (Commedia) — Star City, Lecce: 16:30; Multisala Verdolini: 21:00", "- **Il faro** (Commedia) — Multisala Verdolini: 21:00"),
    ("«Open World» e' un titolo", "- **Jungla: Open World** (avventura) – 28 dic 2026: 14:15, 16:30, 18:15", "- **Jungla: Open World** (avventura) – 28 dic 2026: 18:15"),
    ("una riga per film, senza trattino", "**Il faro** — drammatico, 103 minuti — 18:50 in sala 2\n**La luna** — animazione — 15:10 in sala 1", f"**Il faro** — drammatico, 103 minuti — 18:50 in sala 2{ALTRI}"),
    ("numerate", "1. Il faro: 15:00\n2. La luna: 20:00\n3. Il pozzo: 21:00", f"1. La luna: 20:00\n2. Il pozzo: 21:00{ALTRI}"),
    ("col punto", "- Il faro: 14.10, 20.30, 22.50", "- Il faro: 20.30, 22.50"),
    ("dopo mezzanotte", "- Il faro: 16:00, 22:30, 0:15", "- Il faro: 22:30, 0:15"),
    ("con gli spazi", "- Il faro 14:10 16:30 20:00 22:30", "- Il faro 20:00 22:30"),
    ("i pulsanti restano", "- Il faro: 15:00\n- La luna: 21:00\n\n```scelta\nVuoi altro?\n- Sì\n- No\n```", f"- La luna: 21:00{ALTRI}\n\n```scelta\nVuoi altro?\n- Sì\n- No\n```"),
    ("il pulsante del film uscito va via con lui", "**IL FARO - IL RITORNO**\n15:00\n\n- La luna: 21:00\n- Il pozzo: 22:00\n\n```scelta\nQuale film?\n- Il faro - Il ritorno\n- La luna\n- Il pozzo\n```",
     f"- La luna: 21:00\n- Il pozzo: 22:00{ALTRI}\n\n```scelta\nQuale film?\n- La luna\n- Il pozzo\n```"),
]
for nome, testo, atteso in CAMBIA:
    r = T.solo_quelli(st(Q), testo)
    ver(r == atteso, nome, r)
    ver(T.solo_quelli(st(Q), r) == r, f"{nome}: la seconda volta non cambia piu'", T.solo_quelli(st(Q), r))

for nome, testo in [
    ("solo di pomeriggio in tutto: meglio dirli", "- Il faro: 15:00\n- La luna: 16:00"),
    ("l'orario della cassa", "La biglietteria apre alle 15:30 e chiude alle 22:30.\n\n- Il faro: 21:00"),
    ("da un'ora all'altra", "- Il faro: 17:30-19:45, sala 2\n- La luna: 21:00"),
    ("prezzi e voti", "- Il faro: 21:00, 7.50 €, voto 7.50\n- La luna: 20:00, 10.50 €"),
    ("la durata", "- Il faro (2h 45min): 21:00"),
    ("un riquadro da copiare", "```\n- Il faro: 14:00, 21:00\n```\nEcco."),
    ("una data", "- Il faro, dal 12.01.2027: 21:00"),
    ("nessun orario", "Stasera danno Il faro e La luna."),
    ("chiuso fino alle", "Il parcheggio è gratuito dalle 14:00.\n\n- Il faro: 21:00"),
]:
    ver(T.solo_quelli(st(Q), testo) == testo, f"resta com'e': {nome}", T.solo_quelli(st(Q), testo))

# I conti che la risposta fa a parole: tolti gli orari del pomeriggio devono tornare lo stesso (UCI Meridiana, 30/12/2026, con un'AI vera: «per tutte e tre le proiezioni», e ce n'era una).
for nome, prima, dopo in [
    ("la risposta vera", "All'Aurora fanno **Il faro** alle **13:30, 17:20 e 21:20**.\n\nIl biglietto è **9,90 €** per tutte e tre le proiezioni serali.\n\nDi seguito solo le prime due (se ti interessano):\n- 13:30 — 9,90 €\n- 17:20 — 9,90 €\n- 21:20 — 9,90 €\n\nI prezzi sono quelli del sito.",
     "All'Aurora fanno **Il faro** alle 21:20.\n\nIl biglietto è **9,90 €** per tutte le proiezioni serali.\n\n- 21:20 — 9,90 €\n\nI prezzi sono quelli del sito."),
    ("quanti film", "Ecco i 3 film in programma stasera:\n\n1. **Il faro**: 15:00, 18:30, 21:00\n2. **Mare calmo**: 14:00, 16:30\n3. **Salsedine!**: 20:15", "Ecco i 2 film in programma stasera:\n\n1. **Il faro**: 18:30, 21:00\n2. **Salsedine!**: 20:15" + ALTRI),
    ("quanti spettacoli", "Stasera ci sono 5 spettacoli di Mare calmo: 14:00, 16:00, 18:00, 20:00, 22:00.", "Stasera ci sono 3 spettacoli di Mare calmo: 18:00, 20:00, 22:00."),
    ("ne resta uno solo", "Stasera ci sono **tre proiezioni**: 13:30, 17:20 e 21:20.", "Stasera c'è **una proiezione**: 21:20."),
    ("il numero a parole", "In sala ci sono quattro film:\n- **Alba** 15:00\n- **Barca** 19:00\n- **Casa** 20:00, 22:00\n- **Dado** 21:00", "In sala ci sono tre film:\n- **Barca** 19:00\n- **Casa** 20:00, 22:00\n- **Dado** 21:00" + ALTRI),
    ("tutti e tre, e restano tre", "Tutti e tre i film sono all'Aurora:\n- **Barca** 17:00, 19:00\n- **Casa** 20:00\n- **Dado** 21:00", "Tutti i film sono all'Aurora:\n- **Barca** 19:00\n- **Casa** 20:00\n- **Dado** 21:00"),
    ("film per film", "**Barca** (3 spettacoli): 15:00, 19:00, 21:00\n\n**Casa** (2 spettacoli): 14:00, 20:00", "**Barca** (2 spettacoli): 19:00, 21:00\n\n**Casa** (uno spettacolo): 20:00"),
    ("nella tabella", "I 7 film di stasera:\n| Film | Orari |\n|---|---|\n| Barca | 15:00, 19:00 |\n| Casa | 14:00 |\n| Dado | 21:00 |", "I film di stasera:\n| Film | Orari |\n|---|---|\n| Barca | 19:00 |\n| Dado | 21:00 |" + ALTRI),
    ("in inglese", "Here are the 3 movies tonight:\n- **Boat** 15:00, 19:00\n- **House** 14:00\n- **Dice** 21:00\n\nAll three movies are in English.", "Here are the 2 movies tonight:\n- **Boat** 19:00\n- **Dice** 21:00\n\nAll movies are in English." + ALTRI),
    ("un numero che non c'entra", "Al cinema danno 112 film in Italia. A Lecce: **Barca** 15:00, 19:00. Per tutte e tre le sale il biglietto è 8 €.", "Al cinema danno 112 film in Italia. A Lecce: **Barca** 19:00. Per tutte le sale il biglietto è 8 €."),
    ("il conto era gia' quello della sera", "Stasera restano 2 spettacoli: 15:00, 19:00, 21:00.", "Stasera restano 2 spettacoli: 19:00, 21:00."),
]:
    r = T.solo_quelli(st(Q), prima)
    ver(r.replace("\n\n" + ALTRI.strip(), "") == dopo.replace("\n\n" + ALTRI.strip(), ""), f"i conti tornano: {nome}", r)
for nome, testo in [("niente da togliere, niente da ricontare", "Ecco i 3 film:\n- Il faro: 21:00\n- La luna: 20:00"), ("in un riquadro da copiare", "```\nI 3 film:\n- Il faro: 14:00\n- La luna: 21:00\n```")]:
    ver(T.solo_quelli(st(Q), testo) == testo, f"resta com'e': {nome}", T.solo_quelli(st(Q), testo))

# Chi stasera va a teatro parte di pomeriggio: il treno, il ritrovo, la cena non sono spettacoli (il revisore, 30/12/2026: «- **Treno**: 17:45» spariva, e restava l'arrivo).
TRENO = "stasera vado a teatro a Lecce da Bari: che spettacolo c'è e che treno prendo?"
for q, testo in [
    (TRENO, "Per stasera:\n\n- **Treno**: 17:45\n- **Arrivo**: 19:20\n- **Il faro spento**: 21:00"), (TRENO, "- **Spettacolo**: 20:45\n- **Treno comodo**: 17:45\n- **Ultimo treno utile**: 18:50"), (TRENO, "Prendi il treno delle 17:45, che arriva alle 19:20. Lo spettacolo comincia alle 21:00."),
    (TRENO, "**Treni da Bari**\n- 16:30\n- 17:45\n- 18:50\n\n**Spettacolo**\n- Il faro spento: 21:00"), (TRENO, "Treni Bari → Lecce:\n\n- 16:30\n- 17:45\n- 18:50\n\nLo spettacolo è alle 21:00."), (TRENO, "- Da Bari a Lecce: 16:30, 17:45, 18:50\n- Il faro spento: 21:00"), (TRENO, "| Cosa | Ora |\n|---|---|\n| Treno | 17:45 |\n| Spettacolo | 21:00 |"),
    (Q, "- **Ritrovo dei ballerini**: 17:00\n- **Apertura porte**: 19:30\n- **Inizio**: 20:30"), (Q, "- 17:00 – Ritrovo dei ballerini\n- 19:30 – Porte\n- 20:30 – Spettacolo"), (Q, "- Cena alle 17:45\n- Il faro alle 21:00"), (Q, "- **Prove generali**: 16:00\n- **Spettacolo**: 21:00"), (Q, "- **Ritorno**: 17:50\n- Il faro: 21:00"),
    (Q, "Il faro è alle 21:00. Il bus 12 passa alle 17:20, 17:50, 18:20 e 20:30."), (Q, "Per arrivare c'è la metro: 17:20, 17:50, 18:20.\n\n- Il faro: 21:00"), ("welche filme laufen heute abend im kino?", "- **Zug**: 17:45\n- **Il faro**: 21:00"), ("quels films passent ce soir ?", "- **Départ du bus** : 17:45\n- **Il faro** : 21:00"), ("¿qué películas hay esta noche?", "- **Tren**: 17:45\n- **Il faro**: 21:00"),
]:
    ver(T.solo_quelli(st(q), testo) == testo, f"non e' uno spettacolo: {testo[:50]!r}", T.solo_quelli(st(q), testo))
CON_LUI = {**st(Q), "programmi": {("x", 0): {"film": {"La cena dei cretini": [], "Il faro - Parte Tre": []}}}}
for chi, prima, dopo in [
    (st(Q), "- **Quel treno per Yuma** – 16:30, 21:00\n- **Mare calmo** – 19:00", "- **Quel treno per Yuma** – 21:00\n- **Mare calmo** – 19:00"), (st(Q), "- **Il ritorno di Verdolini** – 16:30, 21:00\n- **Ritorno al faro** – 17:00, 19:00", "- **Il ritorno di Verdolini** – 21:00\n- **Ritorno al faro** – 19:00"),
    (CON_LUI, "- **La cena dei cretini** – 16:30, 21:00\n- **Mare calmo** – 19:00", "- **La cena dei cretini** – 21:00\n- **Mare calmo** – 19:00"), (st(Q), "- **Il faro** – 16:00, 21:00\n  - bus 12 per arrivare: 17:20\n- **Mare calmo** – 19:00", "- **Il faro** – 21:00\n  - bus 12 per arrivare: 17:20\n- **Mare calmo** – 19:00"),
    (st(Q), "- Mare calmo: 18:15 (bus 12 alle 17:50)\n- Il faro: 16:00, 21:00", "- Mare calmo: 18:15 (bus 12 alle 17:50)\n- Il faro: 21:00"), (st(Q), "Dopo cena ci sono:\n\n- Il faro: 16:00, 21:00\n- Mare calmo: 17:00, 19:00", "Dopo cena ci sono:\n\n- Il faro: 21:00\n- Mare calmo: 19:00"),
    ({**CON_LUI, **st("che film danno stasera e che autobus ci va?")}, "- **Il faro**: 16:15, 18:15\n\nBus 12 per il cinema: 17:20, 17:50, 18:20, 20:30.", "- **Il faro**: 18:15\n\nBus 12 per il cinema: 17:20, 17:50, 18:20, 20:30."),
]:
    ver(T.solo_quelli(chi, prima) == dopo, f"e i film si tagliano lo stesso: {prima[:50]!r}", T.solo_quelli(chi, prima))

P = "- **Il faro** — 11:10, 20:30"
GUIDAMI = ("user", "guidami a vedere che film danno stasera su cinemaverdolini.test")
for q, prima, cambia in [("che film danno oggi pomeriggio?", (), 0), ("che film ci sono oggi e stasera?", (), 0), ("che treni ci sono stasera per Lecce?", (), 0), ("che film danno domani?", (), 0), ("dimmi tutti gli orari dei film di stasera", (), 0),
                         ("che spettacoli ci sono stasera a teatro?", (), 1), ("what movies are on tonight?", (), 1), ("al cinema stasera cosa c'è?", (), 1), ("Bologna", (GUIDAMI, ("assistant", "In quale città?")), 1),
                         ("ristoranti aperti stasera", (), 0), ("che film danno su Rai 1 stasera?", (), 1)]:
    r = T.solo_quelli(st(q, prima), P)
    ver((r != P) == bool(cambia), f"{'filtra' if cambia else 'non tocca'}: «{q}»", r)
ver(T.solo_quelli(st(Q), None) is None and T.solo_quelli({"messages": []}, P) == P, "senza testo o senza domanda non si rompe")

t0 = time.time()
for t in ("14:10, " * 3000, "- 14:10\n" * 2800, "1. 20:30\n" * 2500, " " * 19000 + "14:10", "(" * 19000 + "20:30", "**a**\n" * 3000 + "20:30", "14:10 (" * 2800, "| 14:10 | 20:30 " * 1300, "14:10 - " * 2400 + "20:30", "**14:10" * 2800, "# a\n" * 4900 + "14:10, 20:30",
          "- 14:10; 20:30; " * 1200, "\n".join(" " * i + "- 14:10 a" for i in range(180)) + "\n20:30", "14:10. 20:30. " * 1400, "tutti e tre i film " * 1000 + "\n- 14:10\n- 20:30", "i primi due " * 1600 + ":\n- 14:10\n- 20:30", "3 film " * 2600 + "\n- 14:10\n- 20:30", "le prime due (" * 1300 + "):\n- 14:10\n- 20:30"):
    T.solo_quelli(st(Q), t[:20000])
ver(time.time() - t0 < 4, "testi enormi: mai fermo", round(time.time() - t0, 2))
print(f"{ok}/{tot}" + (" TUTTO OK" if ok == tot else ""))
sys.exit(ok != tot)
