"""La risposta bastava cosi', o no? Richieste intere in chat, con un'AI finta e la rete chiusa (29/12/2026).

BUONE: risposte complete, che lo_fa_jack.py e compagnia rimandavano indietro («puoi usare anche…», «se vuoi posso…», «clicca…» dentro a una ricetta): devono arrivare uguali, senza una chiamata in piu'.
PIGRE: risposte che lasciano il lavoro all'utente, si fermano al primo risultato scaduto o promettono e basta: devono tornare indietro almeno una volta.
Le ha scritte chi ha riletto le correzioni del 28/12. Nomi, negozi e cinema sono inventati. Per un caso nuovo: una riga qui, e solo dopo si tocca app/basta_cosi.py."""
import asyncio
import datetime
import json
import pathlib
import socket
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
_NOMI = socket.getaddrinfo


def _chiusa(host, *a, **k):
    if str(host) not in ("127.0.0.1", "::1", "localhost", "None"):
        raise socket.gaierror("rete chiusa per le prove")
    return _NOMI(host, *a, **k)


socket.getaddrinfo = _chiusa
from richiesta_intera import R, esci, ver  # noqa: E402  (vuota le chiavi)
from app import basta_cosi, cerca_bene, formato, ricerca_profonda, search  # noqa: E402

TROVATO = "1. Risultato (https://www.verdolini.test/pagina)\nTesto qualsiasi della pagina."
search.web_search = lambda *_a, **_k: TROVATO
R._pc_dell_utente = lambda u: []


async def _trovate(*_a, **_k):
    return TROVATO



async def _altro(query, *_a, **_k):
    """La seconda ricerca, quella che fa l'app: trova sempre una pagina nuova. Cosi' si vede anche una risposta giusta rifatta senza motivo."""
    return f"- Pagina nuova (https://www.verdolini.test/{len(query)})\nAltro testo della pagina."

for _dove, _nome, _finta in ((R, "_parti_a_cercare", lambda *_a, **_k: asyncio.ensure_future(_trovate())), (ricerca_profonda, "subito", _altro), (ricerca_profonda, "col_dato", _altro)):
    if hasattr(_dove, _nome):
        setattr(_dove, _nome, _finta)
cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 28, 10, 0))


def CERCA(q):
    return "ricerca_web", {"query": q}


def in_chat(domanda, *mosse, prima=(), poi="Ecco."):
    """Chat normale, senza PC: (risposta, note rimandate all'AI, quante volte l'AI e' stata chiamata)."""
    coda, note, volte = list(mosse), [], []

    async def modello(messages, model, tools=None, **k):
        volte.append(1)
        u = messages[-1]
        if u.get("role") == "user" and isinstance(u.get("content"), str) and (u["content"].lstrip().startswith("(Controllo automatico") or "Rispondi comunque con qualcosa" in u["content"] or "Adesso niente strumenti" in u["content"]):
            note.append(u["content"])
        m = coda.pop(0) if coda else poi
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}", "type": "function", "function": {"name": m[0], "arguments": json.dumps(m[1])}}]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda t, d="": None)
        storia = [{"role": "user" if i % 2 == 0 else "assistant", "content": t} for i, t in enumerate(prima)]
        return await R.chat_completion(storia, domanda, username="prova_diverso", conv_id_corrente="c1")
    return asyncio.run(tutto())["reply"], note, len(volte)


BUONE = [   # (richiesta, mosse dell'AI: l'ultima e' la risposta buona, la chat di prima)
    ('trovami un sinonimo di bello', ['Splendido. Puoi usare anche «incantevole» o «magnifico», se il tono è più elegante.'], ()),
    ("trova l'errore in questa frase: qual'è il tuo nome?", ["L'errore è l'apostrofo: devi scrivere «qual è», senza apostrofo, perché è un troncamento."], ()),
    ('trova la x: 2x + 3 = 11', ['x = 4.\n\n1. Sottrai 3 da tutti e due i lati: 2x = 8\n2. Dividi per 2: x = 4\n\nPer controllare basta scrivere 2 · 4 + 3 = 11.'], ()),
    ('trovami un nome per il mio gatto rosso', ['Ecco qualche idea: Zenzero, Pumba, Arancino, Cheddar. Scegli quello a cui si gira quando lo chiami.'], ()),
    ("trovami un titolo per un tema sull'amicizia", ['Ecco tre titoli:\n\n- Un amico è un porto\n- Quello che resta quando litighi\n- In due si ride meglio\n\nSe vuoi posso scriverne altri più ironici.'], ()),
    ('cerca di spiegarmi la fotosintesi come se avessi 8 anni', ["Le piante si cucinano il pranzo da sole: prendono la luce del sole, l'acqua dalla terra e l'aria, e ne fanno zucchero. In cambio ci regalano l'ossigeno. Puoi provare a tenere una piantina al buio per una settimana: vedrai che diventa pallida."], ()),
    ('cerca di convincermi ad andare a correre', ["Dopo dieci minuti il cervello comincia a premiarti, e dopo venti ti senti un'altra persona. Prova a uscire solo per cinque minuti: se vuoi tornare, torni. Di solito non torni."], ()),
    ('trovami una ricetta veloce con le zucchine', ["Pasta con zucchine e menta, 15 minuti:\n\n1. Taglia due zucchine a rondelle e saltale in padella con olio e aglio\n2. Cuoci 200 g di pasta e tieni da parte un mestolo d'acqua\n3. Unisci tutto con menta e pecorino\n\nSe vuoi posso darti anche una versione al forno."], ()),
    ('trovami una scusa per non andare alla festa di stasera', ["Puoi scrivere: «Mi dispiace tantissimo, ho un'emicrania che non mi lascia. Vi penso, brindate anche per me!» È breve, e nessuno chiede altro."], ()),
    ('trovami una rima con cuore per la mia canzone', ['Amore, dolore, fiore, calore, rumore. In una canzone puoi usare «ore» o «ancora» come assonanza.'], ()),
    ("trovami un'idea per la cena di stasera, ho uova e patate", ['Una frittata di patate: affetta sottili due patate, cuocile in padella con olio e cipolla, poi unisci quattro uova sbattute. Dieci minuti per lato e sei a tavola. Se ti va, puoi aggiungere del rosmarino.'], ()),
    ('trova un significato a questo sogno: cadevo da un ponte', ['Sognare di cadere di solito parla di una situazione che senti di non controllare. Prova a chiederti che cosa, in questi giorni, ti sembra che ti sfugga di mano.'], ()),
    ('find a synonym for happy', ['Joyful. You can also use "cheerful" or "content"; if you want something stronger, try "elated".'], ()),
    ("find the mistake in this sentence: he don't like it", ['The mistake is "don\'t": with he, she or it you need to use "doesn\'t". So: "He doesn\'t like it."'], ()),
    ('cercami una parola di 7 lettere che comincia per P e vuol dire coraggio', ['Prodezza ne ha 8, quindi puoi usare «prodigi»? No: la parola giusta è «prestan»… quella che torna è «PIGLIO» con 6. Dimmi se hai qualche lettera già scritta e la trovo.'], ()),
    ('che musei ci sono a Bologna?', [CERCA('musei Bologna'), 'A Bologna ci sono una quindicina di musei, tra cui il MAMbo, il Museo Civico Archeologico e Palazzo Poggi. Puoi visitarli quasi tutti dal martedì alla domenica, dalle 10 alle 18.'], ()),
    ('posso portare il gatto in cabina con Ryanair?', [CERCA('gatto cabina Ryanair'), 'No: Ryanair non accetta animali, tranne i cani guida, quindi non si può portare il gatto né in cabina né in stiva. Per volare con lui puoi scegliere ITA Airways o Lufthansa: in cabina va bene fino a 8 kg, trasportino compreso.'], ()),
    ("devo pagare l'IMU sulla prima casa?", [CERCA('imu prima casa 2026'), "No, sulla prima casa non si paga, tranne se è di lusso (categorie A/1, A/8 e A/9). Se hai una seconda casa invece devi compilare l'F24 entro il 16 giugno e il 16 dicembre."], ()),
    ("si può bere alcol con l'amoxicillina?", [CERCA('amoxicillina alcol'), 'Un bicchiere di vino non è pericoloso, ma è meglio evitare: può peggiorare nausea e mal di stomaco. Con il metronidazolo invece non si può proprio. Se hai dubbi, prova a chiedere al farmacista.'], ()),
    ("com'è finita la partita del Bologna di ieri?", [CERCA('Bologna ieri risultato'), "Il Bologna ha vinto 2 a 1 contro il Verona: gol di Orsolini e Castro, tra cui un rigore al 90'. Se vuoi posso dirti anche la classifica aggiornata."], ()),
    ('mi consigli un ristorante di pesce a Rimini?', [CERCA('ristorante pesce Rimini'), 'Da Verdolini, sul porto: fritto misto e strozzapreti alle vongole, 35-40 euro a testa. Non accettano prenotazioni online, quindi non si può riservare dal sito: ti conviene andare presto, verso le 19:30.'], ()),
    ('a Rimini ci sono spiagge per cani?', [CERCA('spiagge cani Rimini'), "Sì, tre: il Bagno 33, il Bagno 81 e la spiaggia libera di Miramare, tra cui solo l'ultima è gratuita. Al Bagno 81 puoi andare con il cane anche in acqua dopo le 18."], ()),
    ("cos'è il ravvedimento operoso?", [CERCA('ravvedimento operoso'), "È il modo di pagare in ritardo con una sanzione ridotta. Non si può usare se è già arrivata la cartella. Devi compilare un F24 con tre voci: l'imposta, la sanzione e gli interessi."], ()),
    ("che vino abbino all'arrosto di maiale?", ["Un rosso morbido: Dolcetto, Merlot o Lagrein. Se l'arrosto ha una salsa di mele puoi provare anche un Gewürztraminer."], ()),
    ('cosa è successo oggi in Italia?', [CERCA('notizie oggi Italia'), 'Tre notizie di oggi:\n\n- **Maltempo**: allerta arancione in Liguria e in altre tre regioni\n- **Treni**: sciopero finito alle 18\n- **Calcio**: il Bologna ha vinto 2 a 1\n\nSe vuoi posso approfondire una di queste.'], ()),
    ('a che ora chiude la farmacia Verdolini di Lecce?', [CERCA('farmacia Verdolini Lecce orari'), 'Chiude alle 20:00, dal lunedì al sabato. La domenica non ci sono orari pubblicati perché è chiusa; per le urgenze puoi andare alla Farmacia Centrale, aperta 24 ore.'], ()),
    ("sono in ansia per l'esame di domani", ['Ci sta: vuol dire che ci tieni. Stasera prova a chiudere i libri alle nove, prepara la borsa e scrivi su un foglio le tre cose che sai meglio. Domani parti da quelle.'], ()),
    ('è morto il mio cane', ["Mi dispiace tanto. Era uno di famiglia, ed è normale che la casa adesso sembri vuota. Se ti va, raccontami com'era."], ()),
    ('il mio capo può licenziarmi mentre sono in malattia?', ['In generale no: finché dura il periodo di comporto il posto è protetto. Se ti arriva una lettera devi impugnarla entro 60 giorni: ti conviene sentire un sindacato o un avvocato del lavoro prima di rispondere.'], ()),
    ("ho un dolore forte al petto da un'ora", ['Chiama subito il 112. Non guidare tu. Mentre aspetti siediti, allenta i vestiti e non mangiare niente.'], ()),
    ('chi era Alessandro Volta?', ["Un fisico di Como, nato nel 1745: nel 1799 inventò la pila. L'unità di misura della tensione, il volt, si chiama così per lui."], ()),
    ('sì', ['Allora parti così: 20 minuti di camminata, tre volte a settimana. Dopo due settimane prova a correre un minuto ogni cinque.'], ('vorrei iniziare a correre ma ho 50 anni', 'Si può, con calma. Vuoi un programma di quattro settimane?')),
    ('Como', [CERCA('mercato Como sabato'), 'A Como il mercato è il martedì, il giovedì e il sabato, lungo le mura. Il sabato puoi andare fino alle 18.'], ("che giorno c'è il mercato?", 'In quale città?')),
    ('la seconda', ['Ottima scelta: la seconda è la crostata di mele. Ti servono 300 g di farina, 150 g di burro, 100 g di zucchero, un uovo e tre mele. Impasta, stendi, farcisci e cuoci a 180° per 40 minuti.'], ('che dolce faccio con le mele?', 'Due idee: 1. strudel 2. crostata. Quale preferisci?')),
    ("what's a good way to learn Italian fast?", ["Speak from day one. You can try a tandem partner twice a week, and you should look at one short article a day. In three months you'll hold a conversation."], ()),
    ('¿qué puedo ver en Roma en un día?', ['Por la mañana el Coliseo y el Foro; por la tarde Fontana di Trevi, Panteón y Piazza Navona. Puedes visitar el Vaticano si te levantas temprano.'], ()),
    ('comment enlever une tache de vin ?', ["Verse tout de suite de l'eau gazeuse, puis du sel. Tu peux aussi essayer le vinaigre blanc. Ensuite, lave à 30 degrés."], ()),
    ('wie lange kocht man ein weiches Ei?', ['Vier bis fünf Minuten in kochendem Wasser. Du kannst es danach kurz abschrecken, damit es nicht weitergart.'], ()),
]
PIGRE = [
    ('a che ora gioca il Bologna domenica?', [CERCA('orario Bologna domenica'), 'Gli orari li trovi sul sito della Lega Serie A.']),
    ('quanto costa il biglietto per gli Uffizi?', [CERCA('biglietto Uffizi prezzo'), 'Il prezzo cambia con la stagione: puoi consultare il sito ufficiale uffizi.it.']),
    ('che film danno stasera a Como?', [CERCA('film stasera Como'), 'Per i film di stasera ti basta aprire MYmovies e scegliere Como.']),
    ('quanto costa un volo per Parigi a febbraio?', [CERCA('volo Parigi febbraio'), 'I prezzi dei voli li trovi su Skyscanner, che confronta tutte le compagnie.']),
    ('che concerti ci sono a Milano a gennaio?', [CERCA('concerti Milano gennaio'), "Dai un'occhiata a TicketOne: trovi tutte le date di gennaio."]),
    ('quali sono gli orari della biblioteca Salaborsa?', [CERCA('orari Salaborsa'), 'Per gli orari aggiornati visita il sito della biblioteca.']),
    ('quando scade il bando per il servizio civile?', [CERCA('bando servizio civile scadenza'), 'La scadenza è indicata nel bando ufficiale, che trovi sul sito delle Politiche Giovanili.']),
    ("a che ora parte l'ultimo treno da Bologna per Rimini?", [CERCA('ultimo treno Bologna Rimini'), "L'ultimo treno di solito parte dopo le 22. Verifica l'orario esatto sull'app di Trenitalia."]),
    ('quanto costa la PlayStation 5?', [CERCA('prezzo PlayStation 5'), 'Ecco dove guardare i prezzi: Amazon (https://www.amazon.it), Unieuro (https://www.unieuro.it), MediaWorld (https://www.mediaworld.it).']),
    ('what time does the Uffizi open tomorrow?', [CERCA('Uffizi opening hours'), "I can't find the opening hours for tomorrow. You can check the museum's website."]),
    ('how much is the ticket for the Uffizi?', [CERCA('Uffizi ticket'), "I don't see the price here. You should check the official website."]),
    ('how much is the ticket for the Uffizi?', [CERCA('Uffizi ticket'), "I couldn't find the price. You should check the official website."]),
    ('¿cuánto cuesta la entrada a los Uffizi?', [CERCA('entrada Uffizi'), 'No he encontrado el precio. Puedes consultar la página oficial.']),
    ("combien coûte l'entrée aux Offices ?", [CERCA('Offices entrée'), "Je n'ai pas trouvé le prix. Tu peux consulter le site officiel."]),
    ('wie viel kostet der Eintritt in die Uffizien?', [CERCA('Uffizien Eintritt'), 'Den Preis konnte ich nicht finden. Du kannst auf der offiziellen Seite nachschauen.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Procedo subito.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Un attimo e ti dico.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Dammi un minuto che controllo.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Sto verificando le farmacie di turno, ti aggiorno a breve.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Mi informo e torno da te.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Ci penso io, ti faccio sapere.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Ricerca in corso…']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Faccio subito una ricerca sulle farmacie di turno a Bologna.']),
    ("che farmacia di turno c'è stanotte a Bologna?", ['Avvio la ricerca delle farmacie di turno.']),
    ('which pharmacy is open tonight in Bologna?', ["One moment, I'm looking it up."]),
    ('which pharmacy is open tonight in Bologna?', ["On it! I'll get back to you shortly."]),
    ('trovami un concorso aperto per istruttore amministrativo in Emilia Romagna', [CERCA('concorso istruttore amministrativo Emilia Romagna'), 'Ho trovato il concorso del Comune di Verdolini per istruttore amministrativo, ma le domande si sono chiuse il 3 dicembre.']),
    ('trovami un ristorante aperto adesso a Como', [CERCA('ristorante aperto Como'), 'Ho trovato la Trattoria Verdolini, ma il lunedì è chiusa.']),
    ('trovami una mostra da vedere a Milano questo weekend', [CERCA('mostra Milano weekend'), "C'era la mostra su Verdolini a Palazzo Reale, ma è finita il 20 dicembre."]),
    ('trovami un posto per lo spettacolo di sabato a Bologna', [CERCA('spettacolo sabato Bologna'), "Lo spettacolo di sabato all'Arena Verdolini è esaurito."]),
    ("cercami un bando aperto per l'affitto dei giovani a Milano", [CERCA('bando affitto giovani Milano'), "Il bando del Comune di Milano per l'affitto dei giovani è scaduto a ottobre 2026."]),
    ('trovami un ristorante di pesce a Rimini', [CERCA('ristorante pesce Rimini'), 'Ho trovato qualche elenco generico. Se vuoi cerco le recensioni.']),
    ("quanto costa l'abbonamento a Spotify?", ['Il prezzo può essere cambiato: posso cercarlo se vuoi.']),
    ('chi ha vinto il Tour de France 2026?', ['Non ho dati certi sul 2026. Vuoi che cerchi online?']),
]
if __name__ == "__main__":
    t0 = time.time()
    VUOTO = TROVATO
    for q, mosse, prima in BUONE:
        TROVATO = f"{VUOTO}\n{mosse[-1]}"   # quello che dice l'ha letto li': un prezzo o un orario mai visti Jack li toglie, e sarebbe giusto
        r, note, n = in_chat(q, *mosse, prima=prima, poi=mosse[-1])
        ver(not note and " ".join(r.split()) == " ".join(formato.uniforma(mosse[-1]).split()), f"bastava cosi': «{q[:70]}»", (note[:1], r[:300]))
    TROVATO = VUOTO
    for q, mosse in PIGRE:
        r, note, n = in_chat(q, *mosse, poi="RISPOSTA RIFATTA.")
        ver(note or "RIFATTA" in r, f"non bastava: «{mosse[-1][:80]}»", r[:300])
    # Riletto il 30/12/2026: le regole da sole, con altre frasi. «WhatsApp» e «ricevuta» non sono sempre sue, e «scrivi una recensione su TripAdvisor» non e' solo un testo.
    s = lambda q: {"chiesto": q, "user_message": q, "messages": [{"role": "user", "content": q}], "azienda": (False, set())}  # noqa: E731
    for f, si, no in (
            (lambda q: basta_cosi.roba_sua(s(q)),
             ("che appuntamenti ho domani", "quando scade il mio contratto di affitto", "quanto ho speso ieri secondo il registro", "apri il pdf del contratto che ho scaricato ieri", "quanto devo pagare di bolletta questo mese", "come faccio a ritrovare la chat con Fulvio", "cosa significa il messaggio che mi ha mandato la banca", "leggimi l'ultima mail",
              "cos'è questa ricevuta che ho nella mail", "come si chiama il ragazzo nella chat del calcetto", "come recupero la mail di Verdolini", "quanto costa quella fattura del gas", "come faccio a ritrovare la chat con fulvio", "come trovo la mail della maestra", "come cancello i messaggi di fulvio", "apri whatsapp e dimmi come si blocca uno", "come faccio a chiudere le chat", "What is the total of invoice.pdf?", "how much did Verdolini pay in the invoice"),
             ("che mostre ci sono nella galleria d'arte moderna di Bologna", "quanto costa rinnovare la mia patente")),
            (lambda q: basta_cosi.vuole_un_testo(s(q)),
             ("scrivi un post per facebook", "scrivimi un post da mettere su Instagram", "fammi un annuncio per vendere la bici su Subito", "scrivi una recensione per il ristorante Verdolini", "scrivi un annuncio per l'appartamento al mare da affittare a settimana su airbnb"),
             ("scrivi una recensione su TripAdvisor per il ristorante Verdolini", "crea un annuncio su subito per la mia bici", "scrivi un post su facebook con la foto della torta")),
            (basta_cosi.di_testa,
             ("trovami un sinonimo di bello", "trova l'errore in questa frase: qual'è il tuo nome", "trova i verbi in questo testo: domani vado a Lecce", "trovami un titolo per la mia canzone", "scrivi al meccanico: la macchina non parte, può venire a prenderla?", "togli le ripetizioni da questo testo: la casa in pdf è bella", "scrivi al ristorante: annullo la prenotazione di oggi", "il treno parte alle 10: correggi la lettera", "trovami una scusa per non andare alla festa di stasera", "trovami un'idea per la cena di domani"),
             ("trovami un volo: Bologna Parigi il 3 gennaio", "trova un dentista: zona Lecce centro", "trova le parole della canzone Azzurro", "trovami un esempio di contratto di affitto in pdf", "trova l'errore E18 della lavatrice Verdolini", "trova i titoli dei giornali di oggi", "trovami un hotel a Roma per capodanno: siamo in quattro")),
            (lambda q: basta_cosi.li_ha_dati_tutti(s(q.split("|")[0]), q.split("|")[1]),
             ("trovami tre lavatrici con il prezzo|La **Bosch** costa 499 €, la **Candy** 299 € e la **Beko** 279 €.", "trovami due o tre lavatrici con il prezzo|- Bosch: 499 €\n- Candy: 299 €", "trovami un paio di lavatrici con il prezzo|- Bosch: 499 €\n- Candy: 299 €"),
             ("trovami tre lavatrici con il prezzo|La **Bosch** costa 499 € e la **Candy** 299 €.", "trovami tre lavatrici con il prezzo|- Bosch: 499 €\n- Candy: 299 €"))):
        for frasi, voluto in ((si, True), (no, False)):
            for q in frasi:
                ver(bool(f(q)) is voluto, f"{'si' if voluto else 'no'}: «{q[:90]}»")
    print("secondi", round(time.time() - t0, 1))
    esci()
