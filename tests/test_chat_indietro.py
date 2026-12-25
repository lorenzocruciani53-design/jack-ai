"""Una chat letta all'indietro in una chiamata sola (25/12/2026): «cosa mi ha scritto Marta la settimana scorsa?», «gli ultimi 30 messaggi con Piero», «quando mi ha mandato l'indirizzo?».
- fino a dove: giorni, quantita' e parole, dette in sei lingue;
- la lettura: scorre in su, unisce le pagine senza doppioni ne' buchi, si ferma dove serve, torna in fondo; e si ferma subito se l'utente la ferma o prende il mouse;
- di chi e' ogni messaggio, che ora, che giorno, a che cosa risponde; nei gruppi chi l'ha scritto;
- quello che arriva all'AI, anche quando non si trova niente, non ci sta tutto o il tempo e' finito;
- tutta la strada: pc_leggi_schermo con «indietro», i permessi, un programma sul PC non ancora aggiornato.
Una chat finta che da' le scritte come le darebbe il lettore: righe coi loro centri, prese dalle misure di una finestra a tutto schermo, con qualche lettera sbagliata. Niente schermo, niente AI, niente rete."""
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update({k: "" for k in (
    "OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN", "DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY", "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM",
    "VAPID_PUBLIC_KEY", "VAPID_CONTACT_EMAIL", "EMAIL_MITTENTE", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "JACK_PERSONALE",
    "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
    "BRAVE_API_KEY", "SMTP_HOST")})
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_indietro_"))
sys.path.insert(0, str(RADICE))

import asyncio  # noqa: E402
import random  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402
from datetime import date, timedelta  # noqa: E402

from app import (ai_router as R, azioni_pc as A, chat_indietro as C, collegamento_pc, estranei, pc_schermo,  # noqa: E402
                 strumento_giusto, whatsapp_vista as V)

ok = True
OGGI = date(2026, 12, 25)
SETTIMANA = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
C.PAUSA = 0


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else repr(extra)[:1500])
    ok &= bool(condizione)


# ================================================================== una chat finta, vista dal lettore di scritte
def msg(quando, ora, testo, mio=False, chi="", cita=None, tipo=""):
    """«quando»: quanti giorni fa, o una data."""
    return {"g": quando if isinstance(quando, date) else OGGI - timedelta(quando), "ora": ora, "testo": testo, "mio": mio, "chi": chi, "cita": cita, "tipo": tipo}


class Chat:
    """Lo schermo e' largo 1280 punti, i messaggi stanno fra 447 e 1220 con al centro (833) i giorni; una tacca della rotella ne scorre 83. L'ora sta un filo sotto l'ultima riga; fra due righe ci sono
    15,8 punti, fra due messaggi il doppio."""
    SIN, CENTRO, DES, ALTO, BASSO, RIGA, LETTERA = 447, 833, 1220, 51, 650, 15.8, 11.8

    def __init__(self, messaggi, nome="Marta Verdolini", sotto="online", titolo="(2) WhatsApp", casella="Scrivi un messaggio", come=None, tacca=83, larghe=True, caricati=None, seme=7, sbagli=0.012, elenco=True, info=False, stretta=False, specchio=False):
        self.m, self.nome, self.sotto, self.titolo, self.casella, self.tacca, self.larghe = messaggi, nome, sotto, titolo, casella, tacca, larghe
        self.come = come or (lambda g: {0: "Oggi", 1: "Ieri"}.get((OGGI - g).days) or (SETTIMANA[g.weekday()] if (OGGI - g).days < 7 else f"{g:%d/%m/%Y}"))
        self.caricati, self.caso, self.sbagli, self.elenco, self.info = caricati, random.Random(seme), sbagli, elenco, info
        self.gruppo = any(m["chi"] for m in messaggi)
        self.lista, self.specchio = (94, 350), specchio   # «specchio»: come in arabo, con l'elenco a destra
        if stretta:   # la finestra occupa la meta' sinistra dello schermo
            self.SIN, self.CENTRO, self.DES, self.lista = 262, 446, 630, (62, 236)
        self.centro, self.des = ((self.SIN + 980) // 2, 980) if info else (self.CENTRO, self.DES)   # con le informazioni sul contatto aperte a destra la chat e' piu' stretta
        self.azioni, self.su, self.dopo = [], 0, None   # «dopo(self, azione, a)»: quello che succede sul PC mentre Jack legge; un esito al posto del suo
        self.righe, y, giorno, prima = [], 20.0, None, None
        for m in messaggi:
            if m["g"] != giorno:
                giorno, prima = m["g"], None
                self.righe.append((y + 14, self.come(giorno), "centro", True))
                y += 40
            if m["tipo"] == "avviso":
                self.righe.append((y + 14, m["testo"], "centro", False))
                y, prima = y + 34, None
                continue
            y += 14 if prima == (m["mio"], m["chi"]) else 21
            lato = "mio" if m["mio"] else "suo"
            if self.gruppo and not m["mio"] and prima != (m["mio"], m["chi"]):
                self.righe.append((y, m["chi"], lato, False))
                y += 19
            a_capo = self.a_capo(m["testo"]) if m["testo"] and not m["tipo"] else []
            pieno = max(map(self.largo, a_capo or ["Un vocale o una foto, larghi così"]))
            if m["cita"]:
                pieno = max(pieno, *(self.largo(x) + 12 for x in m["cita"]))
                self.righe += [(y + 3, m["cita"][0], f"{lato} rientro {pieno}", False), (y + 20, m["cita"][1], f"{lato} rientro {pieno}", False)]
                y += 43
            if m["tipo"] == "foto":
                y += 200
            if m["tipo"] == "vocale":
                y += 34
                self.righe.append((y, m["testo"], lato + " durata", False))
                self.righe.append((y + 1, m["ora"], lato + " ora", False))
            else:
                for r in a_capo:
                    self.righe.append((y, r, f"{lato} {pieno}", False))
                    y += self.RIGA
                y -= self.RIGA if a_capo else 0
                self.righe.append((y + 4, m["ora"], f"{lato} ora {pieno}", False))
            y += self.RIGA
            prima = (m["mio"], m["chi"])
        self.alta = y + 12

    def largo(self, testo):
        return C._in_lettere(testo) * self.LETTERA

    def a_capo(self, testo):
        righe, r = [], ""
        for p in testo.split():
            if r and self.largo(f"{r} {p}") > (self.des - self.SIN) * (0.54 if self.des - self.SIN > 400 else 0.7):
                righe.append(r)
                r = p
            else:
                r = f"{r} {p}".strip()
        return [*righe, r]

    def massimo(self):
        return max(0, self.alta - (self.BASSO - self.ALTO))

    def letta(self, testo):
        """Il lettore ogni tanto scambia una lettera."""
        return "".join({"l": "I", "o": "0", "i": "l", "a": "o"}.get(c, c) if self.caso.random() < self.sbagli else c for c in testo)

    def pagina(self):
        fuori, cima = [], self.massimo() - self.su

        def metti(testo, sin, y, largo=None, giusto=False):
            largo = (largo or self.largo(testo)) * (1 + self.caso.uniform(-0.01, 0.01))
            x, t = round(sin + largo / 2 + self.caso.uniform(-0.6, 0.6)), testo if giusto else self.letta(testo)
            fuori.append((y, f"- [{1280 - x if self.specchio else x},{round(y + self.caso.uniform(-0.6, 0.6))}{f',{round(largo)}' if self.larghe else ''}] {t}"))
        if self.elenco:
            for i, (nome, ora, testo) in enumerate((("Marta Verdolini", "21:42", "Va bene, a domani allora"), ("Piero", "20:15", "Ti chiamo dopo cena"), ("Calcetto giovedì", "19:58", "Luca: ci sono anch'io"),
                                                    ("Nonna", "Ieri", "Foto"), ("Idraulico", "Ieri", "Passo venerdì mattina"), ("Studio dentistico", "lunedì", "Le ricordiamo l'appuntamento"))):
                y = 95 + i * 48
                metti(nome, self.lista[0], y, giusto=True)
                metti(ora, self.lista[1] - self.largo(ora) * 0.85, y + 1, self.largo(ora) * 0.85, giusto=True)
                metti(testo[:round((self.lista[1] - self.lista[0]) / 7)], self.lista[0], y + 17, min(self.lista[1] - self.lista[0], self.largo(testo) * 0.98), giusto=True)
            metti(("ابحث أو ابدأ دردشة جديدة" if self.specchio else "Cerca o avvia una nuova chat")[:(self.lista[1] - self.lista[0]) // 7], self.lista[0] - 14, 57, min(self.lista[1] - self.lista[0], self.largo("Cerca o avvia una nuova chat")), giusto=True)
        if self.info:
            for i, testo in enumerate(("Info contatto", "File multimediali, link e documenti", "Messaggi effimeri", "Blocca Marta", "Segnala Marta")):
                metti(testo, 1000, 200 + i * 60, giusto=True)
        metti(self.nome, self.SIN, 19, self.largo(self.nome) * 1.13, giusto=True)
        if self.sotto:
            metti(self.sotto, self.SIN, 35, self.largo(self.sotto) * 0.9, giusto=True)
        if self.casella:
            metti(self.casella, self.SIN + 40, 669, self.largo(self.casella) * 1.13, giusto=True)
        sopra = [r for r in self.righe if r[3] and r[0] + self.ALTO - cima <= self.ALTO + 24]
        coperto = self.su and sopra
        if coperto:   # il giorno resta in cima mentre si scorre
            metti(sopra[-1][1], self.centro - self.largo(sopra[-1][1]) * 0.45, self.ALTO + 18, self.largo(sopra[-1][1]) * 0.9, giusto=True)
        for y, testo, dove, _g in self.righe:
            y = y + self.ALTO - cima
            if not self.ALTO + 4 < y < self.BASSO - 4 or coperto and dove == "centro" and y < self.ALTO + 34:
                continue
            parti = dove.split()
            piccolo = self.largo(testo) * (0.78 if "ora" in parti or "durata" in parti else 0.9 if parti[0] == "centro" else 1)
            pieno = next((float(p) for p in parti if p[0].isdigit()), self.largo("Un vocale o una foto, larghi così"))
            inizio = {"centro": self.centro - piccolo / 2, "suo": self.SIN, "mio": self.des - 60 - pieno}[parti[0]]
            if "ora" in parti:
                inizio = self.des - 48 if parti[0] == "mio" else self.SIN + pieno + 14
            elif "rientro" in parti:
                inizio += 6
            elif "durata" in parti:
                inizio += 34
            metti(testo, inizio, y, piccolo, giusto="ora" in parti or parti[0] == "centro" and _g)
        return [r for _y, r in sorted(fuori)][:140]

    async def chiedi(self, azione, a):
        self.azioni.append((azione, dict(a)))
        if self.dopo and (esito := self.dopo(self, azione, a)):
            return esito
        if azione == "schermo_scorri":
            chk_mouse = self.SIN - 60 < (1280 - a["x"] if self.specchio else a["x"]) < self.des and self.ALTO < a["y"] < self.BASSO and 1 <= a["quantita"] <= 30
            if not chk_mouse:
                chk("il mouse sta sopra i messaggi", False, a)
            tetto = min(self.massimo(), self.caricati or 10**9)
            nuovo = max(0, min(tetto, self.su + self.tacca * a["quantita"] * (1 if a["direzione"] == "su" else -1)))
            if self.caricati and nuovo == self.su == tetto < self.massimo():
                self.caricati += 900   # i messaggi piu' vecchi arrivano quando si tocca la cima
            fermo, self.su = nuovo == self.su, nuovo
            return {"ok": True, "testo": "Pagina scorsa.", "riscontro": {"effetto": "uguale" if fermo else "cambiato"}}
        return {"ok": True, "testo": f"SCRITTE SULLO SCHERMO, finestra «{self.titolo}» ([x,y] = il punto da usare con pc_clicca; lette dall'immagine: qualche lettera puo' essere sbagliata).\n"
                                     + "\n".join(self.pagina())}


def leggi(chat, indietro="30", cerca="", **k):
    return asyncio.run(C.leggi(chat.chiedi, indietro, cerca, OGGI, **k))


def lettura(chat, basta=lambda l: False, **k):
    async def tutta():
        l = C.Lettura(chat.chiedi, OGGI)
        await l.in_su(lambda: basta(l), **k)
        await l.in_giu()
        return l
    return asyncio.run(tutta())


FRASI = ["Ciao, come stai?", "Tutto bene, tu?", "Ti mando l'indirizzo della casa nuova: via delle Rose 12, Milano. Suona Verdolini al citofono, terzo piano", "Perfetto grazie!", "Ok", "Sì", "Ci vediamo alle 21:30 davanti al bar",
         "Hai sentito Piero? Diceva che per la cena di sabato mancano ancora due persone e che bisogna prenotare entro domani sera, altrimenti il tavolo grande lo danno a qualcun altro", "Domani non posso, facciamo venerdì?",
         "Per me va bene", "Quanto è venuto il regalo?", "45 euro a testa", "Aahahah", "Non ci credo", "Buonanotte", "Buongiorno!", "Sono in ritardo di 10 minuti", "Ho comprato il pane, il latte e le uova. Serve altro?", "No basta così",
         "Ricordati le chiavi", "La riunione è spostata a giovedì alle 15:00", "Ti chiamo dopo", "Arrivo"]
GRUPPO = {"nome": "Calcetto giovedì", "sotto": "Luca Verdolini, Marta, Piero, Tu"}


def storia(quanti, seme=1, gruppo=False, giorni=18):
    """Una chat inventata: messaggi corti e lunghi, foto, vocali, risposte a un messaggio, gli stessi «Ok» che tornano."""
    r, fuori, g, minuti = random.Random(seme), [], giorni, 9 * 60
    while len(fuori) < quanti:
        minuti += r.choice([0, 0, 1, 1, 2, 3, 7, 15, 40, 120, 200])
        if minuti >= 23 * 60 + 30:
            g, minuti = max(0, g - r.choice([1, 1, 1, 2])), 7 * 60 + r.randrange(120)
        mio, tipo = r.random() < 0.45, r.random()
        k = dict(quando=g, ora=f"{minuti // 60:02d}:{minuti % 60:02d}", testo=r.choice(FRASI), mio=mio, chi="" if mio or not gruppo else r.choice(["Marta", "Piero", "Luca Verdolini"]))
        k |= dict(tipo="foto", testo="") if tipo < 0.05 else dict(tipo="vocale", testo=f"0:{r.randrange(3, 59):02d}") if tipo < 0.09 else dict(cita=(r.choice(["Marta", "Tu"]), "Quanto è venuto il regalo?")) if tipo < 0.14 else {}
        fuori.append(msg(**k))
    return fuori


def diversi(chat, l, da=0):
    """Che cosa non torna fra la chat vera (da quel messaggio in poi) e quella letta."""
    veri, letti = [m for m in chat.m[da:] if m["tipo"] != "avviso"], [m for m in l.messaggi() if not m.avviso]
    if len(veri) != len(letti):
        return [f"erano {len(veri)}, letti {len(letti)}"]
    fuori = []
    for v, m in zip(veri, letti):
        a, b = C.liscio(v["testo"]), C.liscio(m.testo)
        testo = m.testo.startswith("[foto") if v["tipo"] == "foto" else m.testo == f"[vocale di {int(v['testo'][-2:])} secondi]" if v["tipo"] == "vocale" else C._uguali(a, b) or C._stesso_nome(a, b) or len(a) < 6
        if not (testo and (m.giorno, m.ora, m.mio, m.chi, bool(m.cita)) == (v["g"], v["ora"], v["mio"], v["chi"], bool(v["cita"]))):
            fuori.append((v, m))
    return fuori


def in_inglese(g):
    return {0: "Today", 1: "Yesterday"}.get((OGGI - g).days) or (f"{g:%A}" if (OGGI - g).days < 7 else f"{g.month}/{g.day}/{g.year}")


def di_dodici(ora):
    h, m = map(int, ora.split(":"))
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"


def in_arabo(g):
    return {0: "اليوم", 1: "أمس"}.get((OGGI - g).days) or ("الاثنين الثلاثاء الأربعاء الخميس الجمعة السبت الأحد".split()[g.weekday()] if (OGGI - g).days < 7 else f"{g.day}/{g.month}/{g.year}")


# ================================================================== fin dove
def prova_fin_dove():
    g = lambda *a: date(2026, *a)  # noqa: E731 - oggi e' venerdi' 25 dicembre 2026
    for detto, vuole in {
        "30": 30, 30: 30, "ultimi 30 messaggi": 30, "gli ultimi tre messaggi": 3, "venti messaggi": 20, "the last fifty messages": 50, "the last 20 messages": 20, "los últimos 20 mensajes": 20, "les 20 derniers messages": 20, "die letzten 20 Nachrichten": 20, "as últimas 20 mensagens": 20,
        "gli ultimi messaggi di Marta": C.fin_dove("", "", OGGI).quanti, "": 30, None: 30, True: 30, "0": 30,
        "2026-12-15": (g(12, 15), None), "2026-12-01/2026-12-10": (g(12, 1), g(12, 10)), "15 dicembre": (g(12, 15), None), "il 15/12": (g(12, 15), None), "12/24": (g(12, 24), None),
        "oggi": (OGGI, None), "ieri": (g(12, 24), g(12, 24)), "l'altro ieri": (g(12, 23), g(12, 23)), "lunedì": (g(12, 21), g(12, 21)), "sabato scorso": (g(12, 19), g(12, 19)), "3 giorni fa": (g(12, 22), None), "due settimane fa": (g(12, 11), None),
        "settimana scorsa": (g(12, 14), g(12, 20)), "questa settimana": (g(12, 21), None), "novembre": (g(11, 1), g(11, 30)), "un mese": (g(11, 25), None), "l'anno scorso": (date(2025, 1, 1), date(2025, 12, 31)),
        "last week": (g(12, 14), g(12, 20)), "la semana pasada": (g(12, 14), g(12, 20)), "la semaine dernière": (g(12, 14), g(12, 20)), "letzte Woche": (g(12, 14), g(12, 20)), "na semana passada": (g(12, 14), g(12, 20)),
        "yesterday": (g(12, 24), g(12, 24)), "ayer": (g(12, 24), g(12, 24)), "hier": (g(12, 24), g(12, 24)), "gestern": (g(12, 24), g(12, 24)), "ontem": (g(12, 24), g(12, 24)), "a few days ago": None,
        "2027-01-05": (OGGI, None),
        "indirizzo, via": [["indirizzo"], ["via"]], "quando mi ha mandato l'indirizzo": [["indirizzo"]], "la cena di sabato": [["cena", "sabato"]],
    }.items():
        f = C.fin_dove(detto, "", OGGI)
        if vuole is None:
            chk(f"fin dove, «{detto}»: qualche giorno prima di oggi", f.dal and 1 < (OGGI - f.dal).days < 10, f)
        else:
            chk(f"fin dove, «{detto}»", (f.dette if isinstance(vuole, list) else (f.dal, f.al) if isinstance(vuole, tuple) else f.quanti) == vuole, f)
    tutto = [C.fin_dove(x, "", OGGI) for x in ("tutto", "all", "todo", "alles")]
    chk("«tutto»: nessun limite", not any(f.quanti or f.dal or f.parole for f in tutto), tutto)
    f = C.fin_dove("settimana scorsa", "cena", OGGI)
    chk("un periodo e le parole insieme", (f.dal, f.dette) == (g(12, 14), [["cena"]]), f)
    chk("cose senza senso non rompono niente", all(C.fin_dove(x, y, OGGI) for x in ([], {}, -5, "32/13/2026", "…", "a" * 5000) for y in (None, [], 7, "")))


def prova_che_cosa_si_chiede():
    for testo, vuole in {
        "che cosa mi ha scritto Marta la settimana scorsa": "settimana scorsa", "gli ultimi 30 messaggi con Piero": "30", "quando mi ha mandato l'indirizzo?": "indirizzo", "leggimi gli ultimi tre messaggi di Marta": "3", "gli ultimi venti messaggi di Marta": "20",
        "cosa mi ha scritto Marta ieri?": "ieri", "cosa ci siamo detti lunedì?": "lunedì", "cosa mi ha scritto il 15 dicembre?": "15 dicembre", "cosa ha scritto Marta 3 giorni fa?": "3 giorni", "quando mi ha scritto Marta?": "",
        "what did Marta write last week?": "last week", "show me the last 20 messages with Marta": "20", "when did Marta send me the address?": "address", "what did Marta say yesterday?": "yesterday",
        "¿qué me escribió Marta la semana pasada?": "semana pasada", "los últimos 10 mensajes de Marta": "10", "¿cuándo me mandó la dirección?": "dirección", "que m'a écrit Marta la semaine dernière ?": "semaine dernière",
        "les 15 derniers messages de Marta": "15", "quand est-ce qu'elle m'a envoyé l'adresse ?": "adresse", "was hat Marta letzte Woche geschrieben?": "letzte woche", "die letzten 20 Nachrichten von Marta": "20",
        "wann hat mir Marta die Adresse geschickt?": "adresse", "o que a Marta escreveu na semana passada?": "semana passada", "as últimas 20 mensagens da Marta": "20", "quando ela me mandou o endereço?": "endereço",
        "cosa mi ha scritto Marta?": "", "Marta mi ha risposto?": "", "ho messaggi non letti?": "", "any new messages?": "", "dimmi se Marta viene lunedì prossimo": "", "scrivi a Marta che ci vediamo fra 3 giorni": "",
        "rispondi a Marta: ci vediamo alle 21:30": "",
    }.items():
        chk(f"dalla richiesta: {testo}", C.da_chiedere(testo, "Marta") == vuole, C.da_chiedere(testo, "Marta"))
    chk("«Calcetto giovedì» e' il nome del gruppo, non un giorno", not C.da_chiedere("cosa ha scritto Piero nel gruppo Calcetto giovedì?", "Calcetto giovedì"))

    testa = "Adesso, finestra «(3) WhatsApp - Google Chrome» (usa questi numeri con pc_clicca_elemento):\n16. campo di testo: Cerca o avvia una nuova chat\n17. pulsante: Da leggere\n"
    elenco = testa + "18. riga: Marta 21:40 a domani\n19. riga: Mamma Ieri Hai mangiato?\n"
    n = V.nota(elenco, "cosa mi ha scritto Marta la settimana scorsa?")
    chk("la nota di WhatsApp da' gia' la chiamata", "apri la chat cliccando la sua riga, e poi pc_leggi_schermo con indietro = «settimana scorsa»" in n and "questa E' la risposta" not in n, n)
    n = V.nota(elenco + "20. campo di testo: Digita un messaggio per Marta\n", "cosa mi ha scritto Marta ieri?")
    chk("…con la chat gia' aperta non la fa riaprire", "pc_leggi_schermo con indietro = «ieri»" in n and "apri la chat" not in n, n)
    n = V.nota(elenco, "cosa mi ha scritto Marta?")
    chk("…e quando basta l'ultimo messaggio non dice niente di tutto questo", "indietro" not in n and "«a domani»" in n, n)
    chk("…ne' quando c'e' da scrivere", "indietro" not in V.nota(elenco, "scrivi a Marta: ci vediamo lunedì"), V.nota(elenco, "scrivi a Marta: ci vediamo lunedì"))


# ================================================================== la lettura
def prova_lettura():
    casi = {
        "": {}, "programma non aggiornato": {"larghe": False}, "rotella corta": {"tacca": 33}, "rotella lunga": {"tacca": 210}, "programma vecchio, rotella lunga": {"tacca": 120, "larghe": False},
        "messaggi che arrivano piano": {"caricati": 1500}, "informazioni aperte a destra": {"info": True}, "senza l'elenco delle chat": {"elenco": False}, "tante lettere sbagliate": {"sbagli": 0.04},
        "mezzo schermo": {"stretta": True}, "casella che non si riconosce": {"casella": None}, "una bozza nella casella": {"casella": "Ci vediamo dom"}, "in arabo, allo specchio": {"specchio": True, "casella": "اكتب رسالة", "come": in_arabo},
    }
    for nome, k in casi.items():
        for gruppo in (False, True):
            male, azioni = [], 0
            for seme in (1, 2, 3, 4):
                ch = Chat(storia(60, seme, gruppo), seme=seme, **{**(GRUPPO if gruppo else {}), **k})
                l = lettura(ch)
                azioni = max(azioni, len(ch.azioni))
                if (d := diversi(ch, l)) or not l.cima or not l.in_fondo or l.errore or l.buchi or l.nome != ch.nome or ch.su:
                    male.append((seme, l.cima, l.in_fondo, l.errore, l.buchi, l.nome, ch.su, d[:2]))
            chk(f"{'gruppo' if gruppo else 'chat'} di 60 messaggi{', ' + nome if nome else ''}: tutti, una volta sola, con chi, giorno, ora e risposte; e torna in fondo ({azioni} azioni al massimo)", not male, male)
    male = []
    for seme in (1, 2, 3):
        s = storia(60, seme, giorni=30)
        ch = Chat([{**m, "ora": di_dodici(m["ora"])} for m in s], casella="Type a message", come=in_inglese, seme=seme)
        l = lettura(ch)
        ch.m = s
        male += diversi(ch, l)[:2]
    chk("WhatsApp in inglese: «9:42 PM» sono le 21:42, «12/3/2026» il 3 dicembre", not male, male)
    for scritta, ora in {"9:42 p. m.": "21:42", "9:42 م": "21:42", "午後9:42": "21:42", "오전 9:42": "09:42", "下午9:42": "21:42", "9:42 μ.μ.": "21:42", "21h42": "21:42", "Modificato 21:42": "21:42", "21:42 w": "21:42", "1728": "17:28", "25:70": "", "ciao": "", "alle 21": ""}.items():
        chk(f"l'ora «{scritta}»", C.ora_di(scritta) == ora, C.ora_di(scritta))


def prova_chat_corte():
    for nome, k in {"": {}, "programma non aggiornato": {"larghe": False}, "senza «online» sotto il nome": {"sotto": ""}, "mezzo schermo": {"stretta": True}, "casella che non si riconosce": {"casella": None}}.items():
        male = []
        for quanti in (1, 2, 4):
            for seme in (1, 2, 4, 6, 7):
                ch = Chat(storia(quanti, seme, giorni=2), seme=seme, **k)
                l = lettura(ch)
                if not ch.massimo() and (diversi(ch, l) or l.nome != ch.nome or not l.cima):
                    male.append((quanti, seme, l.nome, l.errore, diversi(ch, l)[:2]))
        chk(f"una chat corta, che si vede tutta{', ' + nome if nome else ''}: il nome non e' un messaggio, e i messaggi ci sono", not male, male)
    ch = Chat([msg(1, "21:40", "Ci sei?")], casella="Arrivo fra poc")
    t = leggi(ch, "10")
    chk("quello che sta nella casella non passa per un messaggio mandato", "forse e' nella casella e l'utente non l'ha ancora mandato] «Arrivo fra poc»" in t and "Gli ultimi 1 messaggi" in t, t)


def prova_dove_si_ferma():
    s = storia(200, 5, giorni=45)
    ch = Chat(s)
    intera = lettura(ch)
    tutte = len(ch.azioni)
    chk("200 messaggi: li legge tutti", not diversi(ch, intera), diversi(ch, intera)[:2])
    ch.azioni.clear()
    t = leggi(ch, "10")
    chk("«10»: dieci messaggi, gli ultimi", "Gli ultimi 10 messaggi" in t and sum(r[2:3] == ":" for r in t.split("\n")) == 10 and s[-1]["ora"] in t, t)
    chk("…con poche azioni, e di nuovo in fondo", len(ch.azioni) < tutte / 3 and ch.su == 0 and "La chat e' di nuovo in fondo" in t, (len(ch.azioni), tutte, ch.su))
    giorni = sorted({m["g"] for m in s})
    uno = giorni[-6]
    ch.azioni.clear()
    t = leggi(ch, f"{uno}/{uno}")
    quel_giorno = [m for m in s if m["g"] == uno]
    chk("un giorno solo: i suoi messaggi e nessun altro", sum(r[2:3] == ":" for r in t.split("\n")) == len(quel_giorno) and f"{uno:%d/%m/%Y}" in t and f"{giorni[-5]:%d/%m/%Y}" not in t and len(ch.azioni) < tutte, (t, len(quel_giorno)))
    cerca = [m for m in s if "riunione" in m["testo"]]
    ch.azioni.clear()
    t = leggi(ch, "riunione")
    chk("le parole: si ferma al primo che le ha, con quelli attorno", "TROVATO «riunione»" in t and cerca[-1]["ora"] in t and len(ch.azioni) < tutte, (t, len(ch.azioni)))
    chk("…anche con «cerca»", "TROVATO «riunione»" in leggi(ch, "", "riunione") and "TROVATO" in leggi(ch, "tutto", "riunione"))
    t = leggi(ch, "dentista, notaio")
    chk("quello che non c'e' non si inventa, e si dice fin dove si e' guardato", "NON TROVATO: «dentista» o «notaio»" in t and "200 messaggi letti" in t and "la lente" in t, t)
    t = leggi(Chat(s, nome="Marta Verdolini"), "quando Marta mi ha scritto della riunione")
    chk("il nome di chi scrive non e' una parola da cercare", "TROVATO «riunione»" in t, t)
    vuoto = next(giorni[0] + timedelta(n) for n in range(90) if giorni[0] + timedelta(n) not in giorni)
    t = leggi(ch, f"{vuoto}/{vuoto}")
    chk("un giorno senza messaggi: lo dice, con quello prima e quello dopo", "NESSUN MESSAGGIO" in t and "L'ultimo prima" in t and "Il primo dopo" in t, t)
    t = leggi(ch, "tutto", spazio=4000)
    chk("troppo lungo: gli ultimi, e la chiamata per gli altri", len(t) < 4300 and re.search(r"NON CI STANNO TUTTI: qui sono gli ultimi \d+ di \d+\. Per quelli prima rifai la chiamata con indietro = «\d{4}-\d\d-\d\d/\d{4}-\d\d-\d\d»", t), t[-900:])
    t = leggi(ch, f"{giorni[0]}/{giorni[-1]}", spazio=4000)
    seguito = re.search(r"Per gli altri rifai la chiamata con indietro = «(\S+?)/", t)
    chk("un periodo troppo lungo: comincia dall'inizio e dice da dove riprendere", len(t) < 4300 and seguito and giorni[0] < date.fromisoformat(seguito[1]) < giorni[-1], t[-900:])
    vero, C.time = C.time, type("T", (), {"monotonic": staticmethod(lambda t=[0]: t.__setitem__(0, t[0] + 5) or t[0])})
    try:
        ch.azioni.clear()
        t = leggi(ch, "tutto", secondi=60)
    finally:
        C.time = vero
    chk("il tempo finisce: dice fin dove ha letto, e che di prima non sa niente", re.search(r"Dopo \d\d secondi mi sono fermato: ho letto fino a .*, di quello che c'e' prima non so niente", t) and ch.su == 0 and len(ch.azioni) < tutte, (t[-500:], ch.su))
    t0 = time.perf_counter()
    leggi(Chat(storia(400, 9, giorni=90)), "tutto")
    chk("i conti non rallentano il server", time.perf_counter() - t0 < 15, time.perf_counter() - t0)


def prova_si_muove():
    male = []
    for seme in (1, 2, 3):
        for su in (150, 900, 5000):
            ch = Chat(storia(60, seme), seme=seme)
            ch.su = min(su, ch.massimo())
            l = lettura(ch)
            male += diversi(ch, l)[:1] + ([(seme, su, ch.su)] if ch.su or l.altro else [])
    chk("la chat era aperta piu' in su: comincia lo stesso dal fondo", not male, male)
    s = storia(60, 5)
    ch, nuova = Chat(s), Chat([*s, msg(0, "23:59", "Ci sei ancora?")])

    def arriva(c, azione, a):
        if len(c.azioni) == 9:
            c.su, c.righe, c.alta = c.su + nuova.alta - c.alta, nuova.righe, nuova.alta
    ch.dopo = arriva
    t = leggi(ch, "tutto")
    chk("arriva un messaggio mentre legge: gli altri ci sono tutti, e lo dice", "60 messaggi" in t and "puo' essere arrivato un messaggio" in t and ch.su == 0, t[-500:])
    chk("…e se non arriva niente non lo dice", "puo' essere arrivato" not in leggi(Chat(s), "tutto"))


FERMO = {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» sul PC. Non toccare più niente: digli dove sei arrivato e chiedi come vuole proseguire."}


def prova_interrotta():
    def dalla(quale, esito, azione="schermo_scorri"):
        def dopo(ch, che, a):
            return dict(esito) if che == azione and sum(x[0] == azione for x in ch.azioni) > quale else None
        return dopo
    s = storia(60, 4)
    for nome, esito, azione, dice in (
            ("l'utente preme «Ferma»", FERMO, "schermo_scorri", "FERMATO: l'utente ha premuto «Ferma»"),
            ("l'utente prende il mouse", {"ok": False, "errore": "L'utente sta usando il PC e non l'ha lasciato: chiedigli se puoi continuare."}, "schermo_scorri", "L'utente sta usando il PC"),
            ("lo schermo e' cambiato", {"ok": False, "cambiato": True, "errore": "L'utente ha usato il PC e lo schermo è cambiato: guarda di nuovo lo schermo prima di continuare."}, "schermo_scorri", "lo schermo è cambiato"),
            ("davanti c'e' un'altra finestra", {"ok": True, "testo": "SCRITTE SULLO SCHERMO, finestra «Fattura.docx - Word» ([x,y] = il punto).\n- [600,300] Spett. Ditta"}, "schermo_testo", "un'altra finestra («Fattura.docx - Word»)")):
        ch = Chat(s)
        ch.dopo = dalla(5, esito, azione)
        t = leggi(ch, "tutto")
        chk(f"{nome}: da li' in poi non tocca piu' niente", sum(x[0] == azione for x in ch.azioni) == 6 and ch.azioni[-1][0] == azione, ch.azioni[-3:])
        chk("…dice perche', da' quello che ha letto e dove l'ha lasciata", dice in t and "non so niente" in t and "rimasta scorsa verso l'alto" in t and s[-1]["ora"] in t, t)
        ch = Chat(s)
        ch.dopo = dalla(0, esito, azione)
        t = leggi(ch, "tutto")
        chk("…e se succede subito, solo quello", len(t) < 400 and "CHAT «" not in t and len(ch.azioni) <= 2, t)
    ch = Chat(s)
    ch.dopo = dalla(5, FERMO)
    chk("«FERMATO» e' la prima parola: Jack smette", leggi(ch, "tutto").startswith("FERMATO"))
    ch.dopo = lambda c, azione, a: {"ok": True, "testo": "SCRITTE SULLO SCHERMO, finestra «Documento1 - Word» ([x,y] = il punto).\n- [600,300] Spett. Ditta Verdolini\n- [600,330] con la presente"}
    t = leggi(ch, "30")
    chk("nessuna chat aperta: lo dice, e che cosa fare", t.startswith("NON FATTO") and "Documento1 - Word" in t and "Apri prima la chat giusta" in t, t)


def prova_testo_per_l_ai():
    ch = Chat([msg(3, "09:10", "Ricordi l'indirizzo?", mio=True), msg(3, "09:12", "Via delle Rose 12, suona Verdolini"), msg(1, "21:40", "0:42", tipo="vocale"), msg(1, "21:41", "", tipo="foto"), msg(0, "08:00", "Perfetto grazie!", mio=True, cita=("Marta", "Ci vediamo domani"))], sbagli=0)
    t = leggi(ch, "tutto")
    for che, riga in {"di chi e' la chat": "CHAT «Marta Verdolini», letta scorrendo indietro", "il giorno, col nome": "martedì 22/12/2026", "ieri": "24/12/2026 (ieri)", "i messaggi dell'utente": "09:10 L'utente: Ricordi l'indirizzo?",
                      "quelli dell'altra persona": "09:12 Marta: Via delle Rose 12, suona Verdolini", "un vocale": "21:40 Marta: [vocale di 42 secondi]", "una foto": "21:41 Marta: [foto, video o adesivo]",
                      "a che cosa risponde": "08:00 L'utente (risponde a «Marta: Ci vediamo domani»): Perfetto grazie!", "e' roba scritta da altri": estranei.RICORDA.strip()}.items():
        chk(f"all'AI arriva {che}", riga in t, t)
    chk("…e non lo prende per un ordine", not A.chiede(estranei.RICORDA))
    ch = Chat([msg(2, "09:10", "Chi porta il pallone?", chi="Marta"), msg(2, "09:12", "Io", chi="Piero"), msg(2, "09:13", "Ci sono anch'io", chi="Piero"), msg(2, "09:15", "Bene", mio=True)], sbagli=0, **GRUPPO)
    t = leggi(ch, "tutto")
    chk("in un gruppo c'e' il nome di ognuno, anche sul secondo messaggio di fila", all(x in t for x in ("CHAT «Calcetto giovedì» (gruppo)", "09:10 Marta: Chi porta", "09:12 Piero: Io", "09:13 Piero: Ci sono anch'io", "09:15 L'utente: Bene")), t)


# ================================================================== tutta la strada
def prova_strada():
    s = storia(80, 6)
    chat, chiesti, passati = Chat(s), [], []

    async def chiedi(utente, pc, azione, a=None, attesa=0, **k):
        passati.append((azione, dict(a or {})))
        return await chat.chiedi(azione, a or {})

    async def consenso(utente, dove, avvisa, dettagli, sempre_in=""):
        chiesti.append(dettagli)
        return True
    veri = collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._al_via
    collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = chiedi, consenso

    async def niente(*a, **k):
        return None
    R._al_via = niente

    def strada(argomenti, **stato):
        st = {"username": "prova", "conv_id": "c1", "user_message": "gli ultimi messaggi con Marta", "pc_utente": [{"id": "p", "nome": "PC1", "acceso": True, "versione": "10"}], **stato}
        passati.clear()
        return st, asyncio.run(R._esegui_schermo(st, "pc_leggi_schermo", argomenti))
    try:
        st, t = strada({"indietro": "12", "spiegazione": "leggo i messaggi di Marta"}, modo="auto")
        chk("pc_leggi_schermo con «indietro»: i messaggi, in una chiamata", "Gli ultimi 12 messaggi" in t and chat.su == 0, t)
        chk("…la spiegazione arriva al PC, che la fa vedere all'utente", all(a.get("spiegazione") == "leggo i messaggi di Marta" for _n, a in passati), passati[:2])
        chk("…chiede al PC le larghezze e la rotella senza elenco", all(a.get("larghezze") for n, a in passati if n == "schermo_testo") and all(a.get("senza_elenco") for n, a in passati if n == "schermo_scorri"), passati[:3])
        _st, t = strada({"indietro": "12"}, modo="piano")
        chk("in «Piano» non si tocca la rotella", not passati and "Gli ultimi" not in t, (t, passati))
        _st, t = strada({}, modo="piano")
        chk("…ma le scritte sullo schermo si leggono come sempre", t.startswith("SCRITTE SULLO SCHERMO") and [n for n, _a in passati] == ["schermo_testo"] and "larghezze" not in passati[0][1], (t[:200], passati))
        _st, t = strada({"indietro": "tutto"}, modo="auto", vocale=True)
        chk("a voce la risposta resta corta", len(t) < 2600 and "CHAT «" in t, len(t))
        chat.dopo = lambda c, azione, a: dict(FERMO) if len(c.azioni) > 6 else None
        chat.azioni.clear()
        st, t = strada({"indietro": "tutto"}, modo="auto")
        chk("fermato dall'utente: dopo non parte piu' niente", t.startswith("FERMATO") and st.get("schermo_fermato"), t[:200])
        chat.dopo = None
        n = len(passati)
        t = asyncio.run(R._esegui_schermo(st, "pc_leggi_schermo", {"indietro": "3"}))
        chk("…nemmeno un'altra lettura", t.startswith("FERMATO") and len(passati) == n, t)
    finally:
        collegamento_pc.chiedi, collegamento_pc.chiedi_consenso, R._al_via = veri
    nome, a = strumento_giusto.correggi("pc_leggi_schermo", {"indietro": "30", "direzione": "su"}, R.TOOLS_SCHERMO) or ("pc_leggi_schermo", None)
    chk("«indietro» con una direzione resta una lettura", nome == "pc_leggi_schermo", (nome, a))
    dati = next(t for t in R.TOOLS_SCHERMO if t["function"]["name"] == "pc_leggi_schermo")["function"]["parameters"]["properties"]
    chk("la spiegazione per l'AI resta corta", "indietro" in dati and len(dati["indietro"]["description"]) < 300, len(dati["indietro"]["description"]))


def prova_sul_pc():
    """I due dati nuovi del programma sul PC. La rotella e' finta."""
    voci = [(f"riga {n}", 100, n, 50) for n in range(500)]
    t = pc_schermo._elenco_scritte(voci, 400)
    chk("le scritte con la larghezza, fino a 400", t.startswith("- [100,0,50] riga 0\n") and "altre 100" in t, t[:100])
    chk("…e quelle di sempre come prima", pc_schermo._elenco_scritte([("ciao", 5, 6)]) == "- [5,6] ciao" and "altre 1:" in pc_schermo._elenco_scritte([("x", 1, 1)] * 141))
    giri, attese = [], []
    veri = {n: getattr(pc_schermo, n) for n in ("_pg", "_porta", "_punto_jack", "_dopo")}, pc_schermo.riscontro.prima, pc_schermo.riscontro.posa, pc_schermo.mano.mio
    try:
        pc_schermo._pg = lambda: type("PG", (), {"scroll": staticmethod(giri.append)})
        pc_schermo._porta, pc_schermo._punto_jack, pc_schermo._dopo = lambda *a, **k: None, lambda x, y: (x, y), lambda s: " ELENCO"
        pc_schermo.riscontro.prima, pc_schermo.riscontro.posa, pc_schermo.mano.mio = lambda: None, attese.append, lambda: None
        chk("la rotella senza elenco: scorre, aspetta che si fermi, non rilegge i pulsanti", pc_schermo.scorri({"direzione": "su", "quantita": 3, "x": 600, "y": 300, "senza_elenco": True}) == "Pagina scorsa." and giri == [360] and attese, (giri, attese))
        chk("…e quella di sempre come prima", pc_schermo.scorri({"direzione": "giu", "quantita": 2, "x": 600, "y": 300}) == "Pagina scorsa. ELENCO" and giri[-1] == -240, giri)
    finally:
        for n, f in veri[0].items():
            setattr(pc_schermo, n, f)
        pc_schermo.riscontro.prima, pc_schermo.riscontro.posa, pc_schermo.mano.mio = veri[1:]


def prova_testi_enormi():
    peggio = 0.0
    for testo in ("a" * 40000, "1" * 40000, " " * 40000, "1:" * 20000, "ultimi " * 6000, "- [1,2,3] " * 4000, "quando " * 6000, "l'" * 20000, "| " * 20000, "due settimane " * 3000, "é1.é" * 10000):
        t0 = time.perf_counter()
        C.fin_dove(testo, testo, OGGI)
        C.da_chiedere(testo)
        C.ora_di(testo)
        C._ora_attaccata(testo[:2500])
        C._che_giorno(testo, OGGI)
        C.pagina("\n".join([testo, f"- [600,300] {testo[:2500]}"] * 3), OGGI)
        peggio = max(peggio, time.perf_counter() - t0)
    chk("testi enormi: mai lento", peggio < 4, peggio)


if __name__ == "__main__":
    for prova in (prova_fin_dove, prova_che_cosa_si_chiede, prova_lettura, prova_chat_corte, prova_dove_si_ferma, prova_si_muove, prova_interrotta, prova_testo_per_l_ai, prova_strada, prova_sul_pc, prova_testi_enormi):
        prova()
    print("TUTTO OK" if ok else "QUALCOSA NON VA")
    sys.exit(0 if ok else 1)
