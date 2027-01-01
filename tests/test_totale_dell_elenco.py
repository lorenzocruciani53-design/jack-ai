"""Cinque abbonamenti col prezzo giusto, e sotto «in un anno 883,44 €»: fanno 887,52 (1/1/2027). E le risposte giuste, che devono restare com'erano."""
import random
import time

from casa_finta import fine, stato, ver

from app import fine_lavoro, totale_dell_elenco as T

ELENCO = "- **Filmoteca** — 13,99 €\n- **Musicando** — 16,99 €\n- **Palestra** — 35,00 €\n- **Nuvola Foto 200 GB** — 2,99 €\n- **Ricette Facili** — 4,99 €"
SOPRA = "Quindi quelli che ti scalano ancora ogni mese sono:\n\n"
CHIEDE = "mi dici quali mi stanno ancora scalando tutti i mesi e quanto mi vanno via in un anno ai prezzi di adesso"


def dopo(risposta, chiede=CHIEDE, **altro):
    return T.corretta({**stato(chiede), **altro}, risposta)


VERA = (SOPRA + ELENCO + "\n\n**In un anno, se non togli nessuno, te ne vanno via circa 883,44 € ai prezzi di adesso.**\n\n**La Voce della Valle** l'hai già disdetto (a dicembre ti hanno rimborsato 4,95 €), quindi non conta.\n\n"
        "Se vuoi, posso aiutarti a disdire quelli che non ti servono (ti farebbero risparmiare circa 260 € l'anno).")
ver(dopo(VERA) == VERA.replace("883,44", "887,52"), "il totale dell'anno, e solo quello", dopo(VERA))
ver(fine_lavoro.la_verita(stato(CHIEDE), VERA).count("887,52") == 1, "anche in fondo alla risposta vera")
for nome, scritta, giusta in (
        ("al mese e all'anno", SOPRA + ELENCO + "\n\nIn tutto sono 72,96 € al mese, cioè 875,52 € in un anno.", ("73,96", "887,52")),
        ("la riga del totale nell'elenco", SOPRA + ELENCO + "\n- **Totale**: 74,96 € al mese", ("73,96",)),
        ("ridetto in fondo", SOPRA + ELENCO + "\n\nTotale: 883,44 € all'anno.\n\nQuindi 883,44 € se non cambia niente.", ("Totale: 887,52", "Quindi 887,52")),
        ("la tabella", "| Abbonamento | Al mese |\n|---|---|\n| Filmoteca | 13,99 € |\n| Musicando | 16,99 € |\n| Palestra | 35,00 € |\n\nIn un anno fanno 790,76 €.", ("791,76",)),
        ("uno si paga all'anno", "- Filmoteca: 13,99 € al mese\n- Antivirus: 40,00 € all'anno\n- Palestra: 35,00 € al mese\n\nIn un anno ti vanno via 629,88 €.", ("627,88",)),
        ("prima dell'elenco", "Ogni mese ti vanno via 71,96 € al mese, con questi:\n" + ELENCO, ("73,96",)),
        ("con le migliaia", "Ogni mese paghi:\n- Affitto: 650,00 €\n- Luce: 61,50 €\n\nIn un anno sono 8.528,00 €.", ("8.538,00",))):
    d = dopo(scritta)
    ver(d != scritta and all(g in d for g in giusta), f"corretto: {nome}", d)
for nome, coda in (("torna", "In un anno sono 887,52 €."), ("arrotondato", "In un anno circa 890 €."), ("arrotondato senza dirlo", "In un anno 888 €."), ("prima arrotonda il mese", "Sono 74 € al mese, 888 € l'anno."), ("mille scarsi", "Quasi 900 € l'anno."),
                   ("risparmi", "Togliendo la palestra risparmi 420 € l'anno."), ("senza la Filmoteca", "Senza Musicando in un anno spendi 683,64 €."), ("solo tre", "Solo i primi tre in un anno fanno 791,76 €."), ("quello che ha speso", "Quest'anno hai speso 870,52 € l'anno, perché la Filmoteca è aumentata."),
                   ("con un'altra cosa", "Con l'antivirus compreso, in un anno arrivi a 907,51 €."), ("lontano", "In un anno la bolletta della luce ti costa 640,00 €."), ("il prezzo di uno", "La Palestra da sola è 35,00 € al mese."), ("dieci mesi", "Per 12 mesi, meno i primi due gratis, in un anno fai 868,00 €."),
                   ("nessun periodo", "Il mese scorso la banca ha segnato 72,10 €."), ("la media", "In media sono 72,00 € al mese."), ("un altro titolo", "## La casa\nIn un anno di condominio paghi 880,10 €.")):
    r = f"{SOPRA}{ELENCO}\n\n{coda}"
    ver(dopo(r) == r, f"resta com'era: {nome}", dopo(r))
for nome, r in (("una prova gratis", SOPRA + "- Filmoteca — 13,99 € (primo mese gratis)\n- Palestra — 35,00 €\n\nIn un anno 573,89 €."),
                ("un prezzo che cambia", SOPRA + "- Filmoteca — 7,99 € fino a marzo, poi 13,99 €\n- Palestra — 35,00 €\n\nIn un anno 569,88 €."),
                ("una riga senza prezzo", SOPRA + "- Filmoteca — 13,99 €\n- Palestra\n- Musicando — 16,99 €\n\nIn un anno 380,00 €."),
                ("per due persone", SOPRA + "- Filmoteca — 13,99 €\n- Palestra — 2 x 35,00 €\n\nIn un anno 1.000,00 €."),
                ("ogni due mesi", SOPRA + "- Acqua — 30,00 € ogni due mesi\n- Filmoteca — 13,99 €\n\nIn un anno 520,00 €."),
                ("una disdetta", SOPRA + "- Filmoteca — 13,99 €\n- Giornale — 9,90 € (disdetto)\n- Palestra — 35,00 €\n\nIn un anno 690,00 €."),
                ("non sono cose che si pagano ogni mese", "Ecco la spesa:\n- Pane: 3,20 €\n- Latte: 1,80 €\n\nIn tutto 5,10 €."),
                ("tre mesi nella tabella", "| Voce | Ottobre | Novembre |\n|---|---|---|\n| Filmoteca | 11,99 € | 13,99 € |\n| Palestra | 35,00 € | 35,00 € |\n\nIn un anno 580,00 € al prezzo di adesso."),
                ("dentro a un riquadro di codice", "```\n- a 10,00 € al mese\n- b 20,00 € al mese\n```\nIn un anno 355,00 €."), ("niente", ""), ("non e' un testo", None)):
    chiede = "fammi il conto della spesa" if nome.startswith("non sono") else CHIEDE
    ver(dopo(r, chiede) == r, f"resta com'era: {nome}", dopo(r, chiede))
# ---- i casi del ricontrollo (1/1/2027): il prezzo che cambia, la cosa in piu', la cifra uguale che parla d'altro
TRE = "- Netflix: 12,99 € al mese\n- Spotify: 10,99 € al mese\n- Palestra: 35 € al mese\n\n"   # 58,98 e 707,76
for coda in ("Da gennaio Netflix passa a 13,99: in un anno spenderai 719,76 €.", "Da gennaio Netflix passa a 13,99.\nIn un anno spenderai 719,76 €.", "In un anno spenderai 719,76 €, perché da gennaio Netflix passa a 13,99 €.", "In un anno spenderai 719,76 €.\n\nHo contato Netflix a 13,99 da gennaio.",
             "In un anno spenderai 719,76 €. Netflix aumenta di un euro.", "La palestra ad agosto è chiusa e non si paga: in un anno spendi 672,76 €.", "Se passi al piano annuale di Spotify (99 €) in un anno spendi 674,88 €.", "Con il piano annuale di Spotify in un anno spendi 674,88 €.", "Con le bollette del box arrivi a 725 € l'anno.",
             "Ho 725 foto da mettere via. Con il canone della tv arrivi a 725 € l'anno.", "L'anno prossimo la palestra costerà di più: metti in conto 740 € l'anno.", "In un anno spendi 719,76 € (Netflix a 13,99).", "Spotify lo dividi con Ada: in un anno spendi 690,82 €.", "Quando finisce la promozione, in un anno spendi 719,76 €."):
    ver(dopo(TRE + coda) == TRE + coda, f"resta com'era: {coda[:70]!r}", dopo(TRE + coda))
for coda, giusta in (("Con i prezzi di adesso, in un anno spendi 717,76 €.", "707,76"), ("Se non cambi niente, in un anno spendi 717,76 €.", "707,76"), ("In un anno, senza cambiare niente, sono 717,76 €.", "707,76")):
    ver(dopo(TRE + coda) == TRE + coda.replace("717,76", giusta), f"corretto ancora: {coda}", dopo(TRE + coda))
r = TRE + "Ho 718 foto e 718 canzoni da 718 kB. In un anno spendi 718 €, e per 718 giorni paghi il doppio."
ver(dopo(r) == r.replace("spendi 718 €", "spendi 707,76 €"), "cambia quella cifra li', e non i numeri uguali", dopo(r))
ver(dopo("- Netflix: €12.99 a month\n- Spotify: €10.99 a month\n\nThat's €297.76 a year.").endswith("That's €287.76 a year."), "in inglese resta il punto", dopo("- Netflix: €12.99 a month\n- Spotify: €10.99 a month\n\nThat's €297.76 a year."))
TABELLA = "| Nome | Al mese |\n|---|---|\n| Netflix | 12,99 € |\n| Spotify | 10,99 € |\n| Palestra | 35,00 € |\n\nIn un anno fanno 717,76 €."
ver(dopo(TABELLA) == TABELLA.replace("717,76", "707,76"), "la x di Netflix non e' un «per»", dopo(TABELLA))
for riga in ("| Netflix x2 | 12,99 € |", "| Netflix | 2 x 12,99 € |", "| 2x Netflix | 12,99 € |", "| Netflix ×2 | 12,99 € |"):
    r = TABELLA.replace("| Netflix | 12,99 € |", riga)
    ver(dopo(r) == r, f"questa si' che e' per due: {riga}", dopo(r))
for pezzo in (" ", "\t", "a", "1", "1.", "1,", "€", "con il ", "se ", "da gennaio ", "x1", "non ", "contato "):
    t0 = time.thread_time()
    for x in T._CAMBIA, T._CAMBIERA, T._CON, T._ALTRA_CIFRA, T._RIGA_NO, T._FRASE_NO:
        x.search((pezzo * 60_000)[:60_000] + "§")
    dopo("- a: 1 €\n- b: 2 €\n" + (pezzo * 39_000)[:39_000] + " 8 € all'anno")
    ver(time.thread_time() - t0 < 2, f"sessantamila volte {pezzo!r}", round(time.thread_time() - t0, 2))

r = SOPRA + ELENCO + "\n\nIn un anno 883,44 €."
ver(dopo(r, letti_pc=["Totale annuo previsto: 883,44 €"]) == r, "se quella cifra l'ha letta, resta")

# trecento elenchi a caso: quelli giusti non si toccano mai, in quelli sbagliati di poco torna il totale vero
random.seed(20270101)
bene = male = 0
scrivi = lambda c: f"{c // 100},{c % 100:02d}"  # noqa: E731
for _ in range(300):
    prezzi = [random.choice([random.randint(199, 4999), random.randint(2, 90) * 100]) for _k in range(random.randint(2, 9))]
    anno = sum(prezzi) * 12
    testo = lambda c: SOPRA + "\n".join(f"{random.choice('-*•')} Cosa {'abcdefghi'[i]}: {scrivi(p)} €" for i, p in enumerate(prezzi)) + f"\n\nIn un anno, in tutto, sono {scrivi(c)} €."  # noqa: B023, E731
    giusta, storto = testo(anno), anno + random.choice((-1, 1)) * random.randint(3, max(4, anno // 30))
    bene += dopo(giusta) == giusta
    male += scrivi(anno) + " €." in dopo(testo(storto)) or any(abs(storto - p) < 1 for p in prezzi)
ver(bene == 300, "trecento totali giusti, intatti", bene)
ver(male == 300, "trecento totali storti, corretti", male)
fine()
