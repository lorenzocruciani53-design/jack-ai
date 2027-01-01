"""Che tempo fara' (cielo.py, 24/12/2026): le previsioni vere si chiedono prima dell'AI, solo quando servono, e al servizio va solo il nome del posto.
Frasi inventate, niente rete. Uso: python tests/test_cielo.py"""
import asyncio
import json
import os
import sys
import time
from datetime import date, datetime
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, cielo, strumenti, voce_veloce  # noqa: E402

male = 0
ADESSO = datetime(2026, 12, 24, 12, 50)   # giovedi'
OGGI = ADESSO.date()


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


# ---------------------------------------------------------------- quando si guarda, dove e per che giorno
for frase, luogo, giorno in (
        ("domenica voglio fare la grigliata a Pisa, che dici si può?", "Pisa", date(2026, 12, 27)), ("che tempo fa domani a Bergamo?", "Bergamo", date(2026, 12, 25)), ("che tempo fa a bergamo domani", "bergamo", date(2026, 12, 25)),
        ("il 27 vado al mare a Rimini, conviene?", "Rimini", date(2026, 12, 27)), ("nel weekend a Trento nevica?", "Trento", None), ("stasera posso stendere il bucato a Lecce?", "Lecce", OGGI),
        ("domani picnic da Marta a Siena, si può fare?", "Siena", date(2026, 12, 25)), ("che tempo farà a vallerosa sabato?", "vallerosa", date(2026, 12, 26)), ("a Forte dei Marmi domenica c'è il sole?", "Forte dei Marmi", date(2026, 12, 27)),
        ("previsioni per domani a San Benedetto del Tronto", "San Benedetto del Tronto", date(2026, 12, 25)), ("fa freddo a Praga a Capodanno?", "Praga", date(2027, 1, 1)), ("nei prossimi giorni che tempo mettono a Napoli?", "Napoli", None),
        ("domani regalo la bici a Marco, piove?", "", date(2026, 12, 25)), ("serve l'ombrello oggi?", "", OGGI), ("che tempo fa?", "", OGGI)):
    c = cielo.cosa_guardare(frase, ADESSO)
    ver(f"si guarda: {frase}", c and (c.luogo, c.giorno) == (luogo, giorno), c)
for frase in ("perché piove?", "come si montano gli albumi a neve?", "a che temperatura cuocio l'arrosto a Natale?", "mi piace andare al mare a Rimini", "scrivi un tema sulla pioggia", "domani al mare che mi porto?",
              "quanto costa il traghetto per Capri domani?", "ieri a Bari ha piovuto?", "che tempo verbale è «andavo»?", "ho freddo", "fa freddo in casa, che faccio?", "quando si semina il prato a marzo?", "", None, 7,
              "Mia figlia fa 6 anni sabato, casa piccola e piove. Organizzami il pomeriggio", "cosa facciamo sabato se piove", "siccome fa freddo che minestra faccio domani?"):
    ver(f"non si guarda: {frase}", cielo.cosa_guardare(frase, ADESSO) is None, cielo.cosa_guardare(frase, ADESSO))

for frase in ("dimmi se domani piove", "sabato gita, piove?", "domani esco, e se piove?"):
    ver(f"si guarda: {frase}", cielo.cosa_guardare(frase, ADESSO) is not None)

# ---------------------------------------------------------------- un posto, non una persona: lo dicono le parole prima
for frase, luogo in (
        ("Sabato siamo da Brambilla a Bologna, che tempo fa?", "Bologna"), ("Sabato siamo da Verdolini a Vallerosa, che tempo fa?", "Vallerosa"), ("Sabato grigliata da Verdolini: piove?", ""), ("Domani vado da Brambilla per la grigliata, che tempo fa?", ""),
        ("la grigliata di Verdolini è sabato, che tempo fa?", ""), ("festa per Verdolini in giardino sabato, piove?", ""), ("sabato pranzo a casa di Verdolini in giardino, piove?", ""), ("domani picnic con Verdolini, che tempo fa?", ""),
        ("scrivo a Verdolini che domani c'è la grigliata, piove?", ""), ("porto il vino a Verdolini domani, piove?", ""), ("ho detto a Verdolini che domani piove, è vero?", ""), ("sabato gita a Vallerosa insieme a Verdolini, piove?", "Vallerosa"),
        ("parto da Bologna per Vallerosa domani, che tempo fa?", "Vallerosa"), ("parto da Vallerosa domani mattina, che tempo fa?", "Vallerosa"), ("domenica vado in bici da Vallerosa a Borgoalto, che tempo fa?", "Borgoalto"), ("domenica porto i bambini a Vallerosa, che tempo fa?", "Vallerosa"),
        ("sabato gita sul lago di Vallerosa, che tempo fa?", "Vallerosa"), ("sabato mercatini di Natale di Vallerosa, piove?", "Vallerosa"), ("che tempo danno per Vallerosa domenica?", "Vallerosa"), ("piove su Vallerosa domani?", "Vallerosa"),
        ("il 27 dicembre a Vallerosa piove?", "Vallerosa"), ("domani mattina presto a Vallerosa piove?", "Vallerosa"), ("domani col treno diretto a Vallerosa, piove?", "Vallerosa"), ("presto l'ombrello a Verdolini domani, piove?", ""),
        ("sabato c'è la comunione di Verdolini in giardino, piove?", ""), ("domani col marito di Verdolini in bici, che tempo fa?", ""), ("sabato passeggiata nel centro di Vallerosa, che tempo fa?", "Vallerosa"),
        ("domenica gita a Torre del Greco, piove?", "Torre del Greco"), ("domani a Villa San Giovanni piove?", "Villa San Giovanni"), ("che dici si può fare la grigliata a Vallerosa domenica?", "Vallerosa"), ("domenica giro in Vespa, piove?", ""),
        ("domani grigliata in Via dei Tigli a Bologna, che tempo fa?", "Bologna"), ("sabato festa in Viale Roma 12, piove?", ""), ("sabato siamo in Largo dei Pini a Vallerosa, piove?", "Vallerosa"), ("sabato grigliata in Contrada Pozzo, piove?", ""),
        ("domani a Strada in Chianti piove?", "Strada in Chianti"), ("in provincia di Cuneo a Vallerosa domani piove?", "Vallerosa"), ("alla laurea di Ginevra Verdolini brindiamo fuori sabato, piove?", ""), ("domenica passeggiata sul Lungomare di Vallerosa, piove?", "Vallerosa")):
    ver(f"il posto di: {frase}", cielo.dove(frase) == luogo, repr(cielo.dove(frase)))
for scelto, detto, luogo in (
        ("Verdolini", "Sabato grigliata da Verdolini: piove?", ""), ("casa di Verdolini, Bologna", "Sabato siamo a casa di Verdolini a Bologna, piove?", "Bologna"), ("Brambilla", "Brambilla ci ospita sabato per la grigliata, piove?", ""),
        ("Vallerosa", "sono di Vallerosa, domani piove?", "Vallerosa"), ("Vallerosa", "parto da Vallerosa domani, piove?", "Vallerosa"), ("Vallerosa", "domani piove?", "Vallerosa"), ("Martina Franca", "domani vado a Martina Franca, piove?", "Martina Franca"),
        ("Vallerosa", "sabato giro al castello di Vallerosa e nel centro di Vallerosa, piove?", "Vallerosa"), ("Santa Marinella", "in bici da Santa Marinella a Roma, piove?", "Santa Marinella"), ("Bologna", "sabato da Bologna a Rimini, piove?", "Bologna"), ("", "piove?", ""), (None, "piove?", None),
        # La via, il numero e chi ci abita restano qui: al servizio basta la città, e con l'indirizzo intero non troverebbe niente.
        ("Via dei Tigli 12, Bologna", "domani in via dei Tigli 12 a Bologna piove?", "Bologna"), ("via dei Tigli 12 Vallerosa", "domani in via dei Tigli 12 a Vallerosa piove?", "Vallerosa"), ("viale dei Tigli, Vallerosa", "piove?", "Vallerosa"),
        ("40121 Vallerosa", "piove?", "Vallerosa"), ("Vallerosa 27 dicembre", "piove a Vallerosa il 27 dicembre?", "Vallerosa"), ("333 1234567", "chiama il 333 1234567 e dimmi se domani piove", ""), ("marta@example.com", "piove?", ""),
        ("44.4949, 11.3426", "piove qui? 44.4949, 11.3426", ""), ("Via dei Tigli", "piove in Via dei Tigli?", ""), ("casa di Verdolini, Vallerosa", "sabato a casa di Verdolini a Vallerosa, piove?", "Vallerosa"),
        ("Verdolini", "sabato andiamo a trovare Verdolini, piove?", ""), ("Verdolini", "sabato pranzo a casa Verdolini, piove?", ""), ("Verdolini", "Verdolini mi ha invitato per sabato in giardino, piove?", ""),
        ("Verdolini", "aiuto Verdolini a traslocare giovedì, piove?", ""), ("Verdolini", "Verdolini inaugura il negozio sabato, piove?", ""), ("Verdolini", "sabato si sposa la piccola Verdolini, piove?", ""), ("Verdolini", "vado dagli Verdolini a piedi, piove?", ""),
        ("Ginevra Verdolini", "alla laurea di Ginevra Verdolini brindiamo fuori, piove?", ""), ("Brambilla Lodi", "il battesimo di casa Brambilla Lodi è all'aperto, piove?", ""), ("Ginevra", "domani piove a Ginevra?", "Ginevra"),
        ("Vallerosa", "Vallerosa si scia domenica?", "Vallerosa"), ("Vallerosa", "previsioni Vallerosa per dopodomani", "Vallerosa"), ("Vallerosa", "su Vallerosa arrivano temporali nel pomeriggio?", "Vallerosa"), ("Vallerosa", "allora Vallerosa nevicherà?", "Vallerosa"),
        ("Vallerosa", "ciao\nVallerosa domani?", "Vallerosa"), ("Vallerosa", "porto i bambini a Vallerosa, piove?", "Vallerosa"), ("Vallerosa", "mio cognato sta a Vallerosa, lì piove?", "Vallerosa"),
        ("Via Roma 12", "domani in Via Roma 12 piove?", ""), ("Via Roma, 15 - 40121 Vallerosa (BO)", "piove?", "Vallerosa"), ("Campeggio Il Gabbiano, lungomare Sud, Vallerosa, Umbria", "piove?", "Vallerosa, Umbria"), ("Bar Centrale di piazza Roma", "piove?", ""),
        ("Sabato grigliata da mia cugina a Vallerosa per il compleanno", "Sabato grigliata da mia cugina a Vallerosa per il compleanno, piove?", "Vallerosa"),
        *((p, f"domani a {p} piove?", p) for p in ("Bologna, Italia", "Parigi, Francia", "Piazza Armerina", "Piazza al Serchio", "Strada in Chianti", "Viale", "Vico Equense", "Città di Castello", "Casalecchio di Reno", "Sant'Angelo in Vado",
                                                   "Reggio nell'Emilia", "Bolzano/Bozen", "San Benedetto del Tronto", "Trentino-Alto Adige", "Isola d'Elba", "Los Angeles, California", "Presicce-Acquarica"))):
    ver(f"il posto scelto dall'AI, «{scelto}», in: {detto}", cielo.solo_il_posto(scelto, detto) == luogo, repr(cielo.solo_il_posto(scelto, detto)))
for strano in ("12 \u0301", "12\u00a0\u0301\u0301", "\u200b", "🌧️ 12 🌧️", "…", "12 " * 100, 40121, ["Bologna"], {"a": 1}):   # un'AI puo' scrivere qualunque cosa
    ver(f"un posto che non e' un posto: {str(strano)[:20]!r}", cielo.solo_il_posto(strano, "domani a Bologna piove?") == "", repr(cielo.solo_il_posto(strano, "domani a Bologna piove?"))[:80])
ver("si guarda anche nei messaggi di prima, senza le note", cielo.solo_il_posto("Verdolini", "e domenica?", "Sabato grigliata da Verdolini: piove?\n\n[Nota: a Verdolini]") == "")

# ---------------------------------------------------------------- la nota: il giorno giusto in cima, e niente previsioni inventate
TROVATO = ("Meteo per Pisa, Toscana, Italia. Adesso: coperto, 9°C (percepiti 7°C), umidità 80%, vento 12 km/h.\n- giovedì 24 dicembre: coperto, min 5°C, max 10°C, pioggia 20%\n- venerdì 25 dicembre: sereno, min 3°C, max 11°C, pioggia 5%\n"
           "- sabato 26 dicembre: pioggia debole, min 6°C, max 12°C, pioggia 45%\n- domenica 27 dicembre: temporale, min 7°C, max 11°C, pioggia 90%")
chiesti = []


async def finto(luogo, giorni=3):
    chiesti.append((luogo, giorni))
    return TROVATO


strumenti.meteo = finto
guarda = lambda f: asyncio.run(cielo.guarda(cielo.cosa_guardare(f, ADESSO), OGGI))  # noqa: E731
n = guarda("domenica voglio fare la grigliata a Pisa, che dici si può?")
ver("al servizio va solo il posto, coi giorni che servono", chiesti == [("Pisa", 4)], chiesti)
ver("col temporale dice di no e propone un giorno migliore", cielo.guardato(n) and "domenica 27 dicembre: temporale" in n and "NON va bene" in n and "venerdì 25 dicembre: sereno" in n and "sabato 26 dicembre: pioggia debole" not in n.split("NON va bene")[1], n)
ver("con il sole dice che va bene", "va bene: diglielo" in guarda("domani picnic a Pisa, si può fare?"))
ver("a chi chiede solo che tempo fa non si danno consigli", "all'aperto" not in guarda("che tempo fa domani a Pisa?"))
quante = len(chiesti)
n = guarda("il 3 gennaio vado a Pisa al mare, che tempo fa?")
ver("fra dieci giorni non si sa, e non si chiede", "presto per saperlo" in n and len(chiesti) == quante and not cielo.guardato(n), n)
ver("senza posto si chiede dove", "chiedigliela" in guarda("serve l'ombrello oggi?") and len(chiesti) == quante)
for risposta, parola in (("Non trovo il luogo «Pisa»: prova con il nome della città (e magari il Paese).", "non trova"), ("Il servizio meteo non risponde in questo momento: riprova tra poco.", "non risponde")):
    strumenti.meteo = lambda luogo, giorni=3, r=risposta: asyncio.sleep(0, r)
    n = guarda("che tempo fa domani a Pisa?")
    ver(f"se il servizio {parola} non si inventa", parola in n and not cielo.guardato(n), n)


async def lento(luogo, giorni=3):
    await asyncio.sleep(30)

strumenti.meteo, cielo.ASPETTA = lento, 0.2
ver("se tace non si aspetta per sempre", "non risponde" in guarda("che tempo fa domani a Pisa?"))
strumenti.meteo, cielo.ASPETTA = finto, 6.0

# ---------------------------------------------------------------- lo strumento chiamato dall'AI: anche li' va un posto
def chiama(luogo, detto):
    chiesti.clear()
    stato = {"messages": [{"role": "user", "content": detto}], "username": "", "prefs": {}, "user_message": detto, "chiesto": detto, "passi": [], "nomi_attivi": {"meteo"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "m1", "function": {"name": "meteo", "arguments": json.dumps({"luogo": luogo})}}))
    return [c[0] for c in chiesti], stato["messages"][-1]["content"]

ver("col nome di una persona non si guarda, e si chiede la citta'", (r := chiama("Verdolini", "Sabato grigliata da Verdolini: piove?"))[0] == [] and "in che citta'" in r[1], r)
ver("con la persona e la citta' si guarda la citta'", (r := chiama("casa di Verdolini, Bologna", "Sabato siamo a casa di Verdolini a Bologna, piove?"))[0] == ["Bologna"], r)
ver("con un numero di telefono non si guarda, e si chiede la citta'", (r := chiama("333 1234567", "chiama il 333 1234567, domani piove?"))[0] == [] and "in che citta'" in r[1], r)
ver("con l'indirizzo si guarda la citta'", (r := chiama("Via dei Tigli 12, Bologna", "domani in via dei Tigli 12 a Bologna piove?"))[0] == ["Bologna"], r)
ver("con la citta' si guarda come sempre", (r := chiama("Vallerosa", "domani a Vallerosa piove?"))[0] == ["Vallerosa"], r)

# ---------------------------------------------------------------- nella risposta intera
davanti = []


async def ai_finta(messages, model, tools=None, **k):
    davanti.append(messages[-1]["content"])
    return {"choices": [{"message": {"role": "assistant", "content": "Domenica no: danno temporale, pioggia 90%. Meglio venerdì."}}]}

ai_router._chiama_con_riserve = ai_finta
oggi_vero = datetime.now().date()
r = asyncio.run(ai_router.chat_completion([], "domani voglio fare la grigliata a Pisa, che dici si può?", username=""))
ver("l'AI ha le previsioni accanto alla domanda", davanti and "[Previsioni vere" in davanti[0], davanti[:1])
ver("e tra i passi si vede", any("meteo" in p for p in r.get("passi") or []), r.get("passi"))
davanti.clear()
asyncio.run(ai_router.chat_completion([], "come si fa la grigliata di verdure?", username=""))
ver("senza un giorno e un posto non si guarda", davanti and "revisioni" not in davanti[0], davanti[:1])
ver("a voce, con le previsioni gia' lette, non serve lo strumento", voce_veloce.serve_strumento("che tempo fa domani a Pisa?") and not voce_veloce.serve_strumento(voce_veloce._DEL_TEMPO.sub(" ", "che tempo fa domani a Pisa?")))

da = time.perf_counter()
for t in ("domani a " * 60, "piove " * 70, "A " * 200, "a Pisa " * 57, "il 3 " * 80):
    cielo.cosa_guardare(t, ADESSO)
ver("un compito di grammatica non e' il meteo", not any(cielo.cosa_guardare(x, ADESSO) for x in ("nella frase «nevica da ieri» dov'è il soggetto?", "«fa freddo» è un verbo impersonale?", "un sinonimo di «piove a catinelle»?")))
ver("svelto anche con testi strani", time.perf_counter() - da < 1, round(time.perf_counter() - da, 2))
print(f"\n{male} NON VANNO" if male else "\nTUTTO OK")
sys.exit(1 if male else 0)
