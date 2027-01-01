"""Cinque abbonamenti col prezzo giusto, e sotto «in un anno 883,44 €»: fanno 887,52 (1/1/2027). E le risposte giuste, che devono restare com'erano."""
import random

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
