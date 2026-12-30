"""Gli orari come si scrivono davvero (30/12/2026). Tre persone hanno provato a far sbagliare il controllo degli orari: sparivano quelli giusti, se la pagina li scriveva «8.30/13.00»; passavano le 20:00 dove c'erano le 8:00;
e quando se ne toglieva uno restava «It opens am.» Qui: ogni modo di scriverli per ogni modo di dirli, e quello che resta della frase. Senza AI e senza browser."""
from __future__ import annotations

import datetime
import itertools
import os
import pathlib
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import orari_letti as O  # noqa: E402

O._adesso = lambda: datetime.datetime(2026, 12, 30, 3, 33)
fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


def chat(q, *letti, prima=(), **altro):
    return {"chiesto": q, "user_message": q, "letto_web": True, "modo": "auto", "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "detti_prima": list(prima),
            "messages": [{"role": "system", "content": "Sei Jack. Esempio: alle 9:00."}, {"role": "user", "content": q}, *({"role": "tool", "content": t} for t in letti)], **altro}


# ---- 1. ogni modo di scriverli in una pagina, per ogni modo di dirli
A, B, C, D = (8, 30), (13, 0), (16, 30), (20, 0)


def f(x, s=":", zero=False):
    return f"{x[0]:02}{s}{x[1]:02}" if zero else f"{x[0]}{s}{x[1]:02}"


def tonda(x, s=":"):
    return f(x, s) if x[1] else str(x[0])


def dodici(x, sp="", punti=False):
    return f"{x[0] % 12 or 12}{f':{x[1]:02}' if x[1] else ''}{sp}{('a.m.' if punti else 'am') if x[0] < 12 else ('p.m.' if punti else 'pm')}"


def parole(x):
    return f"{x[0]} e {'mezza' if x[1] == 30 else x[1]}" if x[1] else str(x[0])


PAGINE = {
    "8:30-13:00": f"Verdolini: lun-sab {f(A)}-{f(B)} {f(C)}-{f(D)}", "8.30-13.00": f"Verdolini: lun-sab {f(A, '.')}-{f(B, '.')} / {f(C, '.')}-{f(D, '.')}", "8.30/13.00": f"Verdolini: lun-sab {f(A, '.')}/{f(B, '.')} - {f(C, '.')}/{f(D, '.')}",
    "08:30-13:00,16:30-20:00": f"Verdolini Mo-Sa {f(A, zero=True)}-{f(B, zero=True)},{f(C, zero=True)}-{f(D, zero=True)}", "coi secondi": f"opens {f(A, zero=True)}:00 closes {f(B, zero=True)}:00 opens {f(C, zero=True)}:00 closes {f(D, zero=True)}:00",
    "8.30-13 / 16.30-20": f"Verdolini: {tonda(A, '.')}-{tonda(B)} / {tonda(C, '.')}-{tonda(D)}", "dalle 8 e 30": f"Verdolini: dalle 8 e 30 alle 13 e dalle 16 e 30 alle 20", "dalle 8 e mezza": "Verdolini: dalle 8 e mezza alle 13 e dalle 16 e mezza alle 20",
    "8h30-13h00": f"Verdolini : {f(A, 'h')}-{f(B, 'h')} et {f(C, 'h')}-{f(D, 'h')}", "8 h 30 - 13 h": "Verdolini : 8 h 30 - 13 h et 16 h 30 - 20 h", "8:30am-1pm": f"Verdolini shop: {dodici(A)}-{dodici(B)}, {dodici(C)}-{dodici(D)}",
    "8:30 a.m. to 1 p.m.": f"Verdolini shop: {dodici(A, ' ', True)} to {dodici(B, ' ', True)} and {dodici(C, ' ', True)} to {dodici(D, ' ', True)}", "8:30 bis 13:00 Uhr": f"Verdolini: {f(A)} bis {f(B)} Uhr und {f(C)} bis {f(D)} Uhr",
    "ore 8:30": f"Verdolini apre ore {f(A)} e ore {f(C)}, chiude ore {f(B)} e ore {f(D)}", "uno per riga": f"Verdolini\nLunedì\n{f(A)}\n{f(B)}\n{f(C)}\n{f(D)}", "0830 1300": "Verdolini 0830 1300 1630 2000", "ore 8,30": f"Verdolini: ore {f(A, ',')} - {f(B, ',')} e ore {f(C, ',')} - {f(D, ',')}",
    "in tabella": f"| Lunedì | {f(A)} | {f(B)} | {f(C)} | {f(D)} |", "h 8:30/h 13:00": f"Verdolini: h {f(A)}/h {f(B)} - h {f(C)}/h {f(D)}", "nel codice della pagina": '{"opens":"08:30","closes":"13:00"},{"opens":"16:30","closes":"20:00"}'}
CHE_ORARI = "che orari fa Verdolini?"
DETTE = {
    "dalle 8:30": (CHE_ORARI, lambda a, b, c, d: f"È aperto dalle {f(a)} alle {f(b)} e dalle {f(c)} alle {f(d)}."), "dalle 8.30": (CHE_ORARI, lambda a, b, c, d: f"È aperto dalle {f(a, '.')} alle {f(b, '.')} e dalle {f(c, '.')} alle {f(d, '.')}."),
    "alle 13": (CHE_ORARI, lambda a, b, c, d: f"È aperto dalle {tonda(a)} alle {tonda(b)} e dalle {tonda(c)} alle {tonda(d)}."), "dalle 8 e mezza": (CHE_ORARI, lambda a, b, c, d: f"È aperto dalle {parole(a)} alle {parole(b)} e dalle {parole(c)} alle {parole(d)}."),
    "8:30–13:00": (CHE_ORARI, lambda a, b, c, d: f"- **Lunedì**: {f(a)}–{f(b)} / {f(c)}–{f(d)}"), "8.30/13.00": (CHE_ORARI, lambda a, b, c, d: f"- **Lunedì**: {f(a, '.')}/{f(b, '.')} e {f(c, '.')}/{f(d, '.')}"),
    "alle 08:30": (CHE_ORARI, lambda a, b, c, d: f"Apre alle {f(a, zero=True)} e alle {f(c, zero=True)}, chiude alle {f(b, zero=True)} e alle {f(d, zero=True)}."), "in tabella": (CHE_ORARI, lambda a, b, c, d: f"| Giorno | Mattina | Pomeriggio |\n|---|---|---|\n| Lunedì | {f(a)}-{f(b)} | {f(c)}-{f(d)} |"),
    "apre": ("a che ora apre Verdolini?", lambda a, b, c, d: f"Apre alle {f(a)}."), "chiude": ("a che ora chiude Verdolini?", lambda a, b, c, d: f"Chiude alle {f(d)}, con una pausa dalle {f(b)} alle {f(c)}."), "chiude alle 20": ("a che ora chiude Verdolini?", lambda a, b, c, d: f"Chiude alle {tonda(d)}."),
    "at 8:30 am": ("what time does Verdolini open?", lambda a, b, c, d: f"It opens at {dodici(a, ' ')} and closes at {dodici(d, ' ')}."), "from 8:30 a.m.": ("what time does Verdolini open?", lambda a, b, c, d: f"It's open from {dodici(a, ' ', True)} to {dodici(b, ' ', True)} and from {dodici(c, ' ', True)} to {dodici(d, ' ', True)}."),
    "at 20:00": ("what time does Verdolini open?", lambda a, b, c, d: f"It opens at {f(a)} and closes at {f(d)}."), "bis 20:00 Uhr": ("wann hat Verdolini geöffnet?", lambda a, b, c, d: f"Es ist von {f(a)} bis {f(b)} Uhr und von {f(c)} bis {f(d)} Uhr geöffnet."),
    "à 20h00": ("quels sont les horaires de Verdolini ?", lambda a, b, c, d: f"Il ouvre à {f(a, 'h')} et ferme à {f(d, 'h')}."), "à 20 h": ("à quelle heure ferme Verdolini ?", lambda a, b, c, d: f"Il ferme à {d[0]} h{f' {d[1]}' if d[1] else ''}, avec une pause de {f(b, 'h')} à {f(c, 'h')}."),
    "a las 20:00": ("¿a qué hora abre Verdolini?", lambda a, b, c, d: f"Abre a las {f(a)} y cierra a las {f(d)}."), "às 20h00": ("a que horas abre o Verdolini?", lambda a, b, c, d: f"Abre às {f(a, 'h')} e fecha às {f(d, 'h')}.")}


def piu(x, m):
    return divmod((x[0] * 60 + x[1] + m) % 1440, 60)


accusate, passate, quante = [], [], 0
for (dove, pagina), (come, (q, dice)) in itertools.product(PAGINE.items(), DETTE.items()):
    giusta = dice(A, B, C, D)
    if O.inventati(chat(q, pagina), giusta) or O.togli(chat(q, pagina), giusta) != giusta:
        accusate.append((dove, come, giusta))
    for falsa in ((A, B, C, piu(D, 30)), (piu(A, -30), B, C, D), tuple(piu(x, 10) for x in (A, B, C, D))):
        if (detta := dice(*falsa)) != giusta:
            quante += 1
            if not O.inventati(chat(q, pagina), detta):
                passate.append((dove, come, detta))
ver(not accusate, f"{len(PAGINE)} modi di scriverli e {len(DETTE)} di dirli: quelli giusti restano tutti", accusate[:6])
ver(not passate and quante > 700, f"e i {quante} sbagliati si vedono tutti", (quante, passate[:6]))

# ---- 1b. «9-13 e 15-19»: il 15 comincia un'altra fascia, e non sono i minuti delle 13. Si leggeva «13:15», e «dalle 9 alle 13 e dalle 15 alle 19» spariva
for letto in ("9-13 e 15-19", "9-13, 15-19", "9-13,15-19", "9-13. 15-19 d'estate", "9 - 13 e 15 - 19", "9–13 e 15–19", "9/13 e 15/19", "dalle 9 alle 13 e 15 alle 19", "9.00-13 e 15-19", "9-13 e 15.00-19.00", "9-13, 15:00-19:00", "mar-ven 9-13 e 15-19, sab 10-18"):
    for r in ("È aperta 9.00-13.00 e 15.00-19.00.", "È aperta dalle 9 alle 13 e dalle 15 alle 19.", "- **Mattina**: 9:00–13:00\n- **Pomeriggio**: 15:00–19:00"):
        s = chat("che orari fa la biblioteca Verdolini di Bari?", f"Biblioteca Verdolini: {letto}")
        ver(not O.inventati(s, r) and O.togli(s, r) == r, f"«{letto}»: {r[:40]!r} resta", (O.inventati(s, r), O.togli(s, r)))
    ver(O.inventati(chat("che orari fa la biblioteca Verdolini di Bari?", f"Biblioteca Verdolini: {letto}"), "È aperta dalle 8:30 alle 13 e dalle 15:30 alle 19."), f"«{letto}»: 8:30 e 15:30 no")
for letto, r, no in (("Visite alle 10, 11, 12 e 15", "Le visite sono alle 10, alle 11, alle 12 e alle 15.", "Le visite sono alle 16:00."), ("Spettacoli ore 16, 18, 20 e 22", "Gli spettacoli sono alle 16:00, 18:00, 20:00 e 22:00.", "C'è uno spettacolo alle 21:00."),
                     ("dalle 8 e 15 alle 13", "Apre alle 8:15 e chiude alle 13:00.", "Apre alle 8:30."), ("8,15-13,15 e 16,15-20,15", "È aperto 8:15–13:15 e 16:15–20:15.", "Apre alle 8:45.")):
    s = chat("a che ora sono?", f"Museo Verdolini. {letto}")
    ver(not O.inventati(s, r) and O.inventati(s, no), f"«{letto}»: {r!r} sì, {no!r} no", (O.inventati(s, r), O.inventati(s, no)))

# ---- 2. le 8 e le 20 non sono la stessa cosa
NEGOZIO, MISTI = "Ferramenta Verdolini Trani: da lunedì a sabato 8:00-19:30, domenica chiuso", "sabato 9 gennaio 2027 ore 20:45 Lecce-Torino; teatro sabato ore 21:15; museo 10:00-18:30; farmacia 8:30-13:00 e 16:00-19:45; negozio 10:00-19:45"
for quanti, q, letto, r in (
        (1, "a che ora chiude la ferramenta?", NEGOZIO, "Chiude alle 20:00, dal lunedì al sabato."), (1, "a che ora apre la ferramenta?", NEGOZIO, "Apre alle 7:30, dal lunedì al sabato."), (1, "a che ora apre il negozio?", "Negozio: tutti i giorni 10:00-21:00", "Apre alle 9:00 tutti i giorni."),
        (1, "a che ora parte il treno per Lecce stasera?", "Treno Bari-Lecce: partenze 8:10, 12:40, 17:25", "Stasera parte alle 20:10."), (1, "sto organizzando una serata: a che ora comincia lo spettacolo?", MISTI, "Comincia alle 20:30."), (1, "che turni fa la farmacia? a che ora chiude?", MISTI, "Chiude alle 20:30."),
        (1, "a che ora chiude il negozio al piano di sotto?", MISTI, "Il negozio chiude alle 21:30."), (1, "calendario delle partite del Lecce a gennaio: a che ora gioca in casa?", MISTI, "Gioca in casa sabato 9 gennaio alle 18:00."), (1, "a che ora sono gli allenamenti?", "allenamenti: lun 18:30", "Sono il lunedì alle 19:30."),
        (0, "a che ora chiude la ferramenta?", NEGOZIO, "Chiude alle 19:30."), (0, "a che ora chiude la ferramenta?", NEGOZIO, "Chiude alle 7:30 di sera."), (0, "a che ora chiude la ferramenta stasera?", NEGOZIO, "Stasera chiude alle 7:30."), (1, "a che ora chiude la ferramenta?", NEGOZIO, "Chiude alle 7:30 di mattina e basta."[:27] + "."),
        (0, "a che ora comincia lo spettacolo?", "teatro sabato, alle 9 di sera", "Comincia alle 21."), (0, "a che ora comincia lo spettacolo?", "teatro sabato, alle 9 di sera", "Comincia alle 9 di sera."), (0, "a che ora comincia lo spettacolo?", "teatro sabato, ore 21", "Comincia alle 9."), (1, "a che ora comincia lo spettacolo?", "teatro sabato, ore 21", "Comincia alle 9 di mattina."),
        (0, "what time does it close?", "Mon-Sat 9:00-20:00", "It closes at 8 pm."), (0, "what time does it close?", "Mon-Sat 9:00-20:00", "It closes at 8:00."), (1, "what time does it close?", "Mon-Sat 9:00-20:00", "It closes at 8 am."), (0, "a che ora chiude il bar?", "aperto fino a mezzanotte", "Chiude alle 24."), (0, "a che ora chiude il bar?", "aperto fino alle 00:00", "Chiude a mezzanotte."),
        (0, "a che ora chiude il negozio?", "aperto 9-1 / 4-8", "Chiude alle 20:00, con la pausa dalle 13:00 alle 16:00."), (0, "a che ora chiude il negozio?", "9:00-1:00, 3:30-7:30", "È aperto 9:00–13:00 e 15:30–19:30."),
        (1, "a che ora apre?", "aperto 10:00-18:30", "Il lunedì apre alle 9:00, poi sempre alle 10:00."[:27] + "."), (0, "a che ora chiude?", "aperta 9:00-19:00; ultimo ingresso un'ora prima della chiusura", "Chiude alle 19:00, ultimo ingresso alle 18:00."),
        (0, "a che ora gioca domenica?", "Verdolino-Lecce 2027-01-03 20:45:00", "Gioca domenica 3 gennaio alle 20:45."), (0, "a che ora c'è la messa la domenica?", "messe festive: 8.30/10.00/11.30/18.30", "Le messe sono alle 8:30, 10:00, 11:30 e 18:30.")):
    v = O.inventati(chat(q, letto), r)
    ver(len(v) == quanti, f"{quanti} inventati: {q} «{letto[:40]}» -> {r!r}", v)

# ---- 3. numeri che non sono ore
TUTTO = "Museo Verdolini, Via Roma 12, Bari: aperto 10:00-18:30, chiuso il lunedì. Intero 14 €, ridotto 10 €. Visita guidata per gruppi da 8 a 20 persone, durata 90 minuti. A 5 minuti a piedi, bus 3 e 7, 4 sale, 1.200 opere."
for r in ("Apre alle 10:00. Le visite guidate sono per gruppi dalle 8 alle 20 persone e durano 90 minuti.", "Apre alle 10:00, fino alle 18:30. In mostra ci sono dalle 3 alle 4 sale per piano, 1.200 opere in tutto.", "Apre alle 10:00. Prendi il bus 3 o il 7 e scendi alle 4 fontane; calcola dalle 2 alle 3 ore di visita.",
          "It opens at 10:00. It's at 12 Via Roma, and a full ticket is €14.", "It opens at 10:00; stops at 4 rooms are included.", "Apre alle 10:00. Puoi fare dalle 2 alle 3 lezioni a settimana.", "Apre alle 10:00. Per ritirare un pacco servono dalle 24 alle 48 ore.", "Apre alle 10:00. Per le tavolate dalle 8 alle 12 persone conviene prenotare.",
          "Apre alle 10:00. Il parco è adatto dalle 3 alle 11 candeline.", "Apre alle 10:00. Da qui ci arrivi in 8 minuti, alle 2 rotonde vai dritto.", "Apre alle 10:00. La sala 21 è al piano 2, posti 14 e 15.", "Apre alle 10:00. Sconto del 20% dalle 2 alle 5 paia.", "Apre alle 10:00 e il punteggio di ieri era 3-2.", "Apre alle 10:00, versione 2.10 della guida.", "Apre alle 10:00, voto 4.50 su 5.", "Apre alle 10:00 e ha 4.50 stelle.",
          "Es öffnet um 10:00 Uhr, für Gruppen von 8 bis 20 Personen.", "Il ouvre à 10h00, pour des groupes de 8 à 20 personnes.", "Abre a las 10:00, para grupos de 8 a 20 personas."):
    s = chat("a che ora apre il museo Verdolini di Bari e dov'è?", TUTTO)
    ver(not O.inventati(s, r) and O.togli(s, r) == r, f"non e' un'ora: {r!r}", (O.inventati(s, r), O.togli(s, r)))

# ---- 4. che ore sono adesso lo sa da solo, ma «chiude alle 22:30» detto alle 10:43 no
prima, O._adesso = O._adesso, lambda: datetime.datetime(2026, 12, 30, 10, 43)
for quanti, r in ((1, "È aperta ora, chiude alle 22:30."), (1, "Ora chiude alle 22:30."), (1, "Le visite sono alle 10:45."), (0, "Sono le 10:43 e il museo è aperto."), (0, "Adesso sono quasi le 10:45, è aperto."), (0, "It's 10:43 now and it's open."), (0, "Sono le 10:43: chiude alle 18:30."), (1, "Sono le 10:43: chiude alle 19:30."), (1, "It's open until 22:30.")):
    v = O.inventati(chat("a che ora chiude il museo?", "Museo Verdolini 10:00-18:30"), r)
    ver(len(v) == quanti, f"alle 10:43, {quanti} inventati: {r!r}", v)
O._adesso = prima

# ---- 5. tolto un orario, la frase resta intera e vera; se senza non dice niente, se ne va
Q, L = "a che ora apre e quanto costa?", "Museo Verdolini 10:00-18:30, 14 €"
DOVE, TRENI, MESSE, FERR, VISITE = "a che ora apre?", "Lecce 8:10 Bari 9:40 Frecciargento 12 €", "messe festive 8:00, 10:30, 18:00", "Verdolini 8:00-19:30", "Visite alle 10:00, 12:00 e 15:00"
for q, letto, r, resta in (
        (Q, L, "L'ultima entrata nell'edificio è consentita alle 19:45.", ""), (Q, L, "Ingresso gratuito dopo le 17:00.", ""), (Q, L, "Il museo costa 14 €, ingresso gratuito dopo le 17:00.", "Il museo costa 14 €."), (Q, L, "Costa 14 €, ma dopo le 17:00 costa 7 €.", "Costa 14 €."),
        (Q, L, "Costa 14 €; il parcheggio è gratuito dalle 9:00 alle 13:00.", "Costa 14 €."), (Q, L, "Il museo chiude alle 18:30 e il bar resta aperto fino alle 20:00.", "Il museo chiude alle 18:30."), (Q, L, "Il museo è aperto dalle 10:00 alle 18:30, il bar fino alle 20:00.", "Il museo è aperto dalle 10:00 alle 18:30."),
        (Q, L, "Apre alle 10:00 (il sabato alle 9:00) e chiude alle 18:30.", "Apre alle 10:00 e chiude alle 18:30."), (Q, L, "Oggi, mercoledì, apre alle 9:00 e costa 14 €.", "Oggi, mercoledì, costa 14 €."), (Q, L, "Sì, oggi è aperto: apre alle 9:00.", "Sì, oggi è aperto."), (Q, L, "Il Museo Verdolini, in via Roma 12, apre alle 9:00.", "Il Museo Verdolini, in via Roma 12."),
        (Q, L, "Il museo apre alle 9:00. Il biglietto costa 14 €.", "Il biglietto costa 14 €."), (Q, L, "Il museo apre tutti i giorni alle 9:00 tranne il lunedì.", "Il museo apre tutti i giorni tranne il lunedì."), (Q, L, "Il museo è chiuso il lunedì; gli altri giorni apre alle 9:00.", "Il museo è chiuso il lunedì."), (Q, L, "Il museo apre alle 9:00 e costa 14 €.", "Il museo costa 14 €."),
        (Q, L, "**Orario:** 9:00–19:30\n**Prezzo:** 14 €", "**Prezzo:** 14 €"), (Q, L, "🕒 **Orario**: dalle 9:00 alle 19:30\n💶 **Prezzo**: 14 €\n📍 Via Roma 12", "💶 **Prezzo**: 14 €\n📍 Via Roma 12"), (Q, L, "Museo Verdolini – 9:00/19:30 – 14 €", "Museo Verdolini – 14 €"), (Q, L, "Museo Verdolini (9:00-19:30): 14 €", "Museo Verdolini: 14 €"),
        (Q, L, "Ho guardato sul sito: apre alle 9:00 e chiude alle 19:30, il biglietto costa 14 €.", "Ho guardato sul sito: il biglietto costa 14 €."), (Q, L, "Conviene andare prima delle 9:00, perché c'è meno coda.", ""), (Q, L, "Dalle 9:00 alle 19:00 il museo è aperto a tutti.", "Il museo è aperto a tutti."),
        (Q, L, "It opens at 9:00 and tickets cost €14.", "Tickets cost €14."), (Q, L, "Opening hours: 9:00 am – 7:30 pm. Tickets: €14.", "Tickets: €14."), (Q, L, "Admission is free after 5 pm.", ""), (Q, L, "The museum is open every day from 9:00 to 19:30 except Monday.", "The museum is open every day except Monday."),
        (Q, L, "Abre a las 9:00 y cierra a las 19:30. La entrada cuesta 14 €.", "La entrada cuesta 14 €."), (Q, L, "Das Museum öffnet um 9:00 Uhr und schließt um 19:30 Uhr. Der Eintritt kostet 14 €.", "Der Eintritt kostet 14 €."), (Q, L, "Le musée ouvre à 9h00 et l'entrée coûte 14 €.", "L'entrée coûte 14 €."),
        (DOVE, "Verdolini shop: open Monday-Saturday 9:30am-6:30pm", "The shop on Main Street opens at 10:00 a.m. from Monday to Saturday, and it closes on Sunday.", "The shop on Main Street opens from Monday to Saturday, and it closes on Sunday."), ("what time does it open?", "Monday-Saturday 9:30am-6:30pm", "It opens at 10 am and closes at 7 pm.", ""),
        ("quels sont les horaires ?", "du lundi au samedi de 10h00 à 19h00", "Il ouvre à 9h30 et ferme à 20h30.", ""), ("wann hat es geöffnet?", "Museum 10:00-18:30", "Es ist von 9:30 bis 17:30 Uhr geöffnet, montags geschlossen.", "Montags geschlossen."),
        ("a che ora parte il treno per Bari?", TRENI, "Parte alle 7:55 da Lecce, arriva alle 9:25 a Bari Centrale e costa 12 €.", "Parte da Lecce, arriva a Bari Centrale e costa 12 €."), ("a che ora parte il treno per Bari?", TRENI, "- 8:10 → 9:40, Frecciargento, 12 €\n- 10:20 → 11:55, Regionale, 9 €", "- 8:10 → 9:40, Frecciargento, 12 €\n- Regionale, 9 €"),
        ("a che ora parte il treno per Bari?", TRENI, "Il treno delle 10:20 è un Regionale e costa 9 €.", "Il treno è un Regionale e costa 9 €."), ("a che ora parte il treno per Bari?", TRENI, "Parte alle 8:10 e arriva alle 9:50.", "Parte alle 8:10."),
        ("che palestre ci sono?", "Icos chiude 22:00; MUV chiude 21:30", "- **Icos** – Via Einaudi, 12 – aperta ora, chiude alle 23:45 – 0832 000085\n- **MUV** – Via Bachelet, 23 – chiude alle 21:30", "- **Icos** – Via Einaudi, 12 – aperta ora – 0832 000085\n- **MUV** – Via Bachelet, 23 – chiude alle 21:30"),
        ("a che ora è la messa?", MESSE, "La domenica ci sono tre messe: alle 8:00, alle 10:30 e alle 19:15.", "La domenica ci sono tre messe: alle 8:00 e alle 10:30."), ("a che ora è la messa?", MESSE, "La domenica la messa è alle 9:15 in Duomo e alle 10:30 a Santa Croce.", "La domenica la messa è in Duomo e alle 10:30 a Santa Croce."),
        ("a che ora sono le visite?", VISITE, "Le visite partono alle 10:00, 11:10 e 12:00.", "Le visite partono alle 10:00 e 12:00."), ("a che ora sono le visite?", VISITE, "Le visite partono alle 9:20, 10:00 e 12:00.", "Le visite partono alle 10:00 e 12:00."), ("a che ora sono le visite?", VISITE, "La visita guidata in italiano è alle 11:10 e dura un'ora.", "La visita guidata in italiano dura un'ora."),
        ("a che ora chiude?", FERR, "Chiude alle 20:15, quindi fai in tempo.", ""), ("a che ora chiude?", FERR, "Chiude alle 20:15. Fai in tempo.", ""), ("a che ora chiude?", FERR, "Oggi chiude alle 20:15 e domani è chiuso.", "Domani è chiuso."), ("a che ora chiude?", FERR, "Chiude alle 20:00, con una pausa dalle 13:00 alle 16:40.", ""),
        ("che corsi ci sono?", "classica bambini lunedì e mercoledì 16:45-17:45, 48 €/mese", "La classica per bambini è il lunedì e il mercoledì dalle 17:00 alle 18:00 e costa 48 € al mese.", "La classica per bambini è il lunedì e il mercoledì e costa 48 € al mese."),
        ("che farmacia è di turno stanotte?", "Farmacia Verdolini, viale Marche 14, 20:00-8:30, tel. 0832 123456", "Stanotte è di turno la **Farmacia Verdolini**, viale Marche 14: è aperta dalle 20:00 alle 7:30. Telefono 0832 123456.", "Stanotte è di turno la **Farmacia Verdolini**, viale Marche 14. Telefono 0832 123456."),
        (DOVE, "Museo Verdolini: lun 10-14, 14 €", "| Giorno | Apre | Chiude |\n|---|---|---|\n| Lunedì | 10:00 | 14:00 |\n| Martedì | 9:00 | 19:00 |\n\nIl biglietto costa 14 €.", "| Giorno | Apre | Chiude |\n|---|---|---|\n| Lunedì | 10:00 | 14:00 |\n\nIl biglietto costa 14 €."),
        (DOVE, FERR, "Verdolini:\n- apertura: 8:20\n- chiusura: 19:30\n- telefono 0832 123456", "Verdolini:\n- chiusura: 19:30\n- telefono 0832 123456")):
    n = O.togli(chat(q, letto), r)
    dove = [n.find(x[:22]) for x in (O.ALCUNI, O.NESSUNO, O.QUESTI) if x[:22] in n]
    ver(dove and n[:min(dove)].strip() == resta, f"resta {resta!r}", n)

# ---- 6. ogni pagina si legge una volta sola: a ogni risposta il controllo passa dieci volte
grande = chat("a che ora apre?", *(" | ".join(f"Verdolini {i} {k}: lun-sab {8 + k % 3}.30/13.00 - 16.{10 + k % 49}/20.00, durata {k % 90 + 5} minuti" for k in range(260)) for i in range(40)))
tempi = []
for _ in range(2):
    t = time.perf_counter()
    O.inventati(grande, "Apre alle 7:01 e chiude alle 23:59.")
    tempi.append(time.perf_counter() - t)
ver(tempi[1] < 0.5 and tempi[1] * 4 < tempi[0], "la seconda volta le quaranta pagine non si rileggono", tempi)

# tolti gli orari, chi li annunciava non li annuncia piu'
CINEMA = "Mano 1: «Cinema Verdolini» (https://cinemaverdolini.test/)\nCHE COSA C'E' SCRITTO:\nDune\nAvengers\nSalute!"
for capo, dopo in (("Ecco invece gli orari completi delle proiezioni di stasera al Cinema Verdolini.", "Ecco invece le proiezioni di stasera al Cinema Verdolini."), ("Ecco gli orari dei film di stasera:", "Ecco i film di stasera:"), ("Ecco gli orari di stasera:", "Ecco gli orari di stasera:"),
                   ("Qui sotto gli orari degli spettacoli:", "Qui sotto gli spettacoli:")):
    r = O.togli(chat("che film danno stasera su cinemaverdolini.test?", CINEMA), f"{capo}\n\n- **Dune**: 20:10, 22:40\n- **Avengers**: 21:15\n- **Salute!**: 19:50")
    ver(dopo in r and "20:10" not in r and "Avengers" in r, f"«{capo}» diventa «{dopo}»", r)

# «Telefona alle 2-3 più comode»: due o tre piscine, non le due. Rimandata indietro un'AI vera che non aveva scritto nessun orario (30/12/2026).
for frase, si in (("Telefona alle 2-3 più comode e chiedi i corsi", False), ("chiama alle 2 o 3 più vicine", False), ("chiama dalle 2-3 persone che conosci", False), ("manda una mail alle 2/3 agenzie più grandi", False), ("alle 2-3 sale che ti interessano", False), ("scrivi alle 4-5 strutture più vicine", False),
                  ("passa alle 2-3 del pomeriggio", True), ("chiama alle 9-10 se vuoi trovarli", True), ("ci vediamo alle 2", True), ("alle 8 puntuali", True), ("alle 8 precise", True), ("aperto dalle 9-13 e 15-19", True), ("alle 9 - 10 di mattina", True)):
    ver(bool(O._ore(frase, True, False)) == si, f"«{frase}»: {'un orario' if si else 'quante sono'}", O._ore(frase, True, False))

# ---- 7. l'orario in grassetto se ne va con i suoi asterischi, e la frase che resta non dice il contrario: «chiude», da solo, vuol dire che e' chiuso (AI vere, 30/12/2026)
PISCINA_SAB = "Piscina comunale. Sabato 10:00. Ingresso 6 €."
for r, resta in (("Il sabato chiude alle **18:00** (apre alle 10:00), secondo il sito del Comune.", "Il sabato apre alle 10:00, secondo il sito del Comune."), ("Il sabato apre alle 10:00 e chiude alle 18:00 (ultimo ingresso alle 17:15), secondo il sito.", "Il sabato apre alle 10:00, secondo il sito."),
                 ("Il sabato la piscina chiude alle 18:00 (sabato apre alle 10:00).", "Il sabato la piscina apre alle 10:00."), ("Il sabato apre alle 10:00 (chiude alle 18:00).", "Il sabato apre alle 10:00."), ("- **Sabato**: chiude alle 18:00 (apre alle 10:00)", "- **Sabato**: apre alle 10:00"),
                 ("The pool closes at **6:00 pm** (opens at 10:00 am), according to the website.", "The pool opens at 10:00 am, according to the website."), ("Il venerdì chiude alle 18:00 (il sabato apre alle 10:00).", "Il venerdì (il sabato apre alle 10:00).")):
    n = O.togli(chat("a che ora chiude la piscina il sabato?", PISCINA_SAB), r)
    ver(n.startswith(resta) and "**." not in n and "****" not in n and "18:00" not in n and "6:00" not in n.replace("10:00", ""), f"di «{r[:50]}» resta «{resta}»", n)
for r in ("Chiude alle **18:00**, come scrive il Comune.", "Sabato: 10:00 – 18:00 (la domenica chiusa)"):
    n = O.togli(chat("a che ora chiude la piscina il sabato?", PISCINA_SAB), r)
    ver("18:00" not in n and "**" not in n and "10:00" in n and not n.lower().startswith(("chiude", "sabato")), "se non resta niente si dice quello che c'era scritto", n)

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
