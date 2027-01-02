"""Gli strumenti che Jack puo' usare, come vengono descritti all'AI: nome, a cosa serve, cosa chiede.

Stava in ai_router.py, diviso il 22/12/2026: li' i nomi restano gli stessi (ai_router li importa da qui)."""
from __future__ import annotations


from . import provider_ai
from . import ragionamento
from . import altre_chat
from . import elimina_chat
from . import passi_pc


def _categoria_richiesta(messaggio: str) -> str:
    """La categoria usata per scegliere il modello più adatto (si usa sia per OpenRouter
    sia per gli altri servizi): non solo "codice o no", ma l'etichetta di capacità vera e
    propria (vedi provider_ai.capacita_modello), cosi' la stessa logica guida la scelta
    ovunque nel router invece di avere criteri diversi in punti diversi."""
    if ragionamento.valuta(messaggio).categoria == ragionamento.CODICE:
        return provider_ai.CAPACITA_CODICE
    return provider_ai.CAPACITA_GENERICO


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calcola",
            "description": (
                "Calcolatrice esatta: usala per OGNI calcolo numerico non banale (percentuali, interessi, "
                "potenze, radici, trigonometria) invece di fare i conti a mente. Operatori + - * / // % ** e "
                "funzioni sqrt, sin, cos, tan, log, ln, exp, abs, round, min, max, fattoriale; costanti pi, e. "
                "Conta anche date e ore (scadenze, durate, orari d'arrivo): «2026-12-22 14:00 + 14*8 ore», «2027-08-15 - 2026-12-22». "
                "Se l'utente chiede di usare la Calcolatrice del PC, usa quella (pc_apri «calcolatrice»), non questa."
            ),
            "parameters": {
                "type": "object",
                "properties": {"espressione": {"type": "string", "description": "es. 1200*(1+0.03)**5 oppure sqrt(2)*pi"}},
                "required": ["espressione"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "data_ora",
            "description": "Data e ora attuali (e giorno della settimana): usala quando serve sapere che giorno e' oggi o che ore sono, anche in un'altra citta'.",
            "parameters": {
                "type": "object",
                "properties": {"fuso": {"type": "string", "description": "fuso IANA, es. Europe/Rome, America/New_York, Asia/Tokyo (predefinito: quello in cui vive l'utente)"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "prezzo_finanziario",
            "description": (
                "Prezzo attuale in tempo reale di un'azione/ETF, una criptovaluta, o il tasso di cambio tra due "
                "valute. Dati reali da fonti pubbliche: usalo sempre che serva un prezzo o un cambio di oggi, "
                "non inventarlo e non usare un numero che ricordi a memoria (cambia nel tempo)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["azione", "cripto", "cambio"], "description": "tipo di dato richiesto"},
                    "simbolo": {
                        "type": "string",
                        "description": (
                            "ticker dell'azione (es. AAPL; i titoli italiani finiscono con .MI: ENI.MI), "
                            "nome/simbolo della criptovaluta (es. bitcoin, ETH), "
                            "o le due valute per il cambio (es. USD/EUR)"
                        ),
                    },
                },
                "required": ["tipo", "simbolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "meteo",
            "description": "Meteo attuale e previsioni (fino a 7 giorni) di una citta', con dati reali. Usala per qualsiasi domanda sul meteo o sul tempo che fara'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "luogo": {"type": "string", "description": "citta', es. Milano oppure Parigi, Francia"},
                    "giorni": {"type": "integer", "description": "quanti giorni di previsione (1-7, predefinito 3)"},
                },
                "required": ["luogo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ricerca_web",
            "description": (
                "Cerca informazioni aggiornate sul web. Usala quando la domanda "
                "richiede dati recenti, attuali o che potresti non conoscere con "
                "certezza: notizie, prezzi, orari, eventi, versioni software, ecc. "
                "Anche per consigliare che cosa comprare, nuovo o usato: guarda pure nei negozi."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "la query di ricerca"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ricerca_approfondita",
            "description": (
                "Cerca e legge insieme fino a 5 pagine, tornando i passi che rispondono con la fonte. Usala per prezzi, "
                "orari, confronti, notizie e tutto cio' che va verificato: meglio di ricerca_web piu' letture una a una."
            ),
            "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "cosa vuoi sapere"}},
                           "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_pagina_web",
            "description": (
                "Apre e legge il contenuto vero di una pagina web o di un PDF a partire dal suo "
                "link. Usala sempre quando l'utente condivide un link o ti chiede di leggere, "
                "riassumere o commentare una pagina, un video (YouTube lo guardi davvero) o un profilo: non limitarti a commentare l'indirizzo."
            ),
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string", "description": "il link da leggere (con http:// o https://)"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ricorda_informazione",
            "description": (
                "Salva un fatto su questo utente nel suo profilo a lungo termine, così te lo "
                "ricordi anche in conversazioni future, non solo in questa chat. Usala da solo, senza "
                "chiedere, quando l'utente condivide qualcosa di stabile e utile su di sé (chi è, lavoro "
                "o studi, gusti, persone care, progetti), non per dettagli minori o validi solo per questa chat."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "testo": {"type": "string", "description": "il fatto da ricordare, breve, in terza persona e in italiano (es. «Lavora come grafico a Torino»)"},
                    "categoria": {
                        "type": "string",
                        "enum": ["su_di_te", "lavoro", "gusti", "persone", "progetti", "altro"],
                        "description": "su_di_te = chi è (età, città, carattere); lavoro = lavoro e studio; gusti = gusti e interessi; persone = persone care e animali; progetti = progetti e obiettivi; altro",
                    },
                },
                "required": ["testo", "categoria"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elenca_informazioni_salvate",
            "description": (
                "Elenca i fatti attualmente salvati nel profilo a lungo termine di questo utente. "
                "Usala se te lo chiede (es. 'cosa ricordi di me?')."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dimentica_informazione",
            "description": (
                "Rimuove dal profilo a lungo termine i fatti che corrispondono a un indizio "
                "(una parola o frase). Usala quando l'utente ti chiede di dimenticare qualcosa. Toglie OGNI ricordo "
                "che contiene l'indizio: dallo preciso (almeno 4 caratteri), mai una sillaba o una parola generica."
            ),
            "parameters": {
                "type": "object",
                "properties": {"indizio": {"type": "string", "description": "parola o frase (almeno 4 caratteri) che identifica cosa dimenticare"}},
                "required": ["indizio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cerca_nelle_conversazioni_passate",
            "description": (
                "Cerca per parola chiave nelle conversazioni passate di questo utente, anche "
                "quelle non più tra le ultime visibili. Una ricerca automatica gira già da sola "
                "prima di ogni tua risposta (vedi sopra, se presente, 'trovato automaticamente "
                "nelle conversazioni passate'): usa invece questo strumento quando quella non "
                "basta, per provare con parole diverse o più precise."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "parola o frase da cercare"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "avvia_lavoro_in_sottofondo",
            "description": (
                "Fa partire un LAVORO LUNGO IN SOTTOFONDO: lo porti avanti da solo (anche per molti minuti), con "
                "aiutanti in parallelo, ricerche vere su piu' fonti e un controllo finale; il risultato arriva in "
                "questa chat con una notifica, e intanto l'utente puo' continuare a scriverti. Usalo quando l'utente "
                "chiede qualcosa di grosso che richiede molte ricerche o passaggi (ricerca completa/approfondita, "
                "confronto di tanti prodotti o opzioni, report, analisi di mercato, piano dettagliato, raccolta di "
                "tante informazioni), oppure quando dice «in sottofondo», «con calma», «avvisami quando hai finito», "
                "«intanto parliamo d'altro». NON usarlo per domande normali che puoi risolvere subito. Non serve per "
                "lavori sul computer o sul codice. Dopo averlo avviato rispondi in UNA o due frasi che ci stai "
                "lavorando e che lo avviserai: non anticipare il risultato."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "richiesta": {"type": "string", "description": "la richiesta completa e autosufficiente, con tutto il contesto "
                                  "della conversazione che serve (chi legge non vede la chat)"},
                    "titolo": {"type": "string", "description": "titolo breve del lavoro, 2-6 parole"},
                },
                "required": ["richiesta", "titolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lavori_in_sottofondo",
            "description": "Dice a che punto sono i lavori in sottofondo dell'utente (in corso e finiti nelle ultime 24 ore). "
                           "Usalo quando chiede «a che punto sei?», «hai finito?», «cosa stai facendo?».",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ferma_lavoro_in_sottofondo",
            "description": "Ferma un lavoro in sottofondo in corso, dato il suo id (vedi lavori_in_sottofondo).",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "string", "description": "id del lavoro da fermare"}},
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_promemoria",
            "description": (
                "Crea un promemoria: a quella data/ora Jack manda una notifica push all'utente "
                "(se l'ha attivata nelle impostazioni), anche se non ha la chat aperta. Usala "
                "quando l'utente chiede di essere avvisato/ricordato di qualcosa in futuro. "
                "Calcola tu la data/ora esatta a partire da quello che dice (es. 'domani alle 9') "
                "usando come riferimento data_ora, e scrivila in ISO 8601 con l'ora dell'utente (quella del posto "
                "in cui vive: per chi vive in Italia l'ora italiana) e SENZA fuso (niente Z ne' +00:00)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "testo": {"type": "string", "description": "cosa ricordare, breve e chiaro"},
                    "quando": {"type": "string", "description": "data e ora nel futuro, ISO 8601, es. 2026-12-10T09:00:00"},
                    "ripeti": {"type": "string", "enum": ["", "ore", "giorno", "settimana", "lavorativi", "mese", "anno"],
                               "description": "solo se deve ripetersi: ogni 3 ore (solo con avvisa_se), ogni giorno, ogni "
                                              "settimana, dal lunedi' al venerdi', ogni mese o ogni anno (compleanni, scadenze)"},
                    "avvisa_se": {"type": "string",
                                  "description": "compiti di notte: per «avvisami se/quando…» (il volo scende sotto 300 €, "
                                                 "esce il biglietto, cambia il risultato). Metti qui la condizione, in testo "
                                                 "cosa controllare, esegui=true e ripeti (ore o giorno). Jack controlla da "
                                                 "solo e avvisa SOLO quando e' vera, poi smette; dura al massimo 30 giorni."},
                    "buongiorno": {"type": "boolean",
                                   "description": "true per il buongiorno di ogni mattina (tempo, impegni, notizie): ripeti "
                                                  "giorno, esegui true, testo vuoto o con le richieste in piu'. Resta pronto "
                                                  "anche per «Alexa, chiedi a Jack il buongiorno»."},
                    "esegui": {"type": "boolean",
                               "description": "true se a quell'ora devi FARE tu il lavoro (cercare notizie, preparare un "
                                              "riassunto...) e far trovare il risultato, non solo ricordarlo. Allora in "
                                              "testo scrivi la richiesta completa. Non puoi agire sul computer."},
                },
                "required": ["testo", "quando"],
            },
        },
    },
    {  # Idea → app online (app/pubblicate.py)
        "type": "function",
        "function": {
            "name": "pubblica_app",
            "description": (
                "Mette ONLINE una piccola app o pagina web che scrivi tu (gioco, calcolatore, invito, lista, quiz, sito "
                "di una pagina...) e da' un link che chiunque puo' aprire dal telefono, anche senza Jack. Usala quando "
                "l'utente vuole un'app/sito/pagina «da mandare», «online», «con un link», o dice «fammi un'app che...». "
                "Scrivi UN SOLO file HTML completo e curato, con CSS e JavaScript dentro, adatto al telefono, in italiano. "
                "La pagina online non parla con altri siti: niente fetch, moduli o immagini verso server esterni, tranne "
                "librerie da jsdelivr, unpkg o cdnjs, caratteri di Google, foto da images.unsplash.com, mappe OpenStreetMap, "
                "video YouTube, meteo da api.open-meteo.com, cambi da api.frankfurter.dev, criptovalute da api.coingecko.com. "
                "I dati restano nel browser di chi la usa e li ritrova quando la riapre: localStorage, scritto a ogni modifica, solo "
                "testo (niente foto, al massimo 500 mila caratteri). Niente campi password, carte o codici segreti, niente "
                "pagine che imitano banche o marchi. Per correggerla ripubblica con lo stesso id."),
            "parameters": {
                "type": "object",
                "properties": {
                    "titolo": {"type": "string", "description": "nome breve dell'app"},
                    "html": {"type": "string", "description": "il file HTML completo"},
                    "id": {"type": "string", "description": "solo per aggiornare un'app gia' online: il suo id (stesso link)"},
                },
                "required": ["titolo", "html"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "app_online",
            "description": "Elenca le app che l'utente ha messo online con i loro link, o ne ritira una (il link smette di funzionare).",
            "parameters": {
                "type": "object",
                "properties": {
                    "azione": {"type": "string", "enum": ["elenca", "ritira"]},
                    "id": {"type": "string", "description": "per ritira: l'id dell'app"},
                },
                "required": ["azione"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elenca_promemoria",
            "description": "Elenca i promemoria ancora in attesa (non scaduti) di questo utente.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_promemoria",
            "description": "Elimina un promemoria dato il suo id (vedi elenca_promemoria).",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "string", "description": "id del promemoria da eliminare"}},
                "required": ["id"],
            },
        },
    },
    *altre_chat.STRUMENTI,
    {
        "type": "function",
        "function": {
            "name": "archivia_chat",
            "description": (
                "Chiude (archivia) delle chat dell'utente: «chiudi tutte le chat di Code», «archivia le chat vecchie». "
                "Spariscono dall'elenco ma restano intere, e si riprendono da Impostazioni > Chat: fallo subito, senza "
                "chiedere conferma. Per cancellarle per sempre c'e' elimina_chat. Racconta solo l'esito che ti restituisce."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "quali": {"type": "string", "enum": list(elimina_chat.QUALI),
                              "description": "jack_code = le sessioni di Jack Code («le chat di code»); chat = le chat "
                                             "normali; tutte = entrambe"},
                    "cerca": {"type": "string",
                              "description": "facoltativo: solo le chat col titolo che contiene queste parole"},
                },
                "required": ["quali"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_chat",
            "description": (
                "Elimina davvero delle chat dell'utente, quando te lo chiede («cancella tutte le chat di Jack Code», "
                "«elimina le chat sulla Vespa»). In chat compare un pulsante rosso con quante e quali: si eliminano "
                "solo se l'utente preme «Elimina», e non si recuperano. La chat in cui state parlando, quelle protette "
                "dal PIN e quelle dove stai ancora rispondendo restano. Usa solo questo strumento per cancellare chat: "
                "mai il PC o la pagina di Jack aperta sul PC. Non chiedere conferma a parole: la chiede il pulsante. Per "
                "«chiudi le chat» usa archivia_chat. Racconta solo l'esito che ti restituisce."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "quali": {"type": "string", "enum": list(elimina_chat.QUALI),
                              "description": "jack_code = le sessioni di Jack Code; chat = le chat normali (anche "
                                             "quelle nei progetti); tutte = entrambe"},
                    "cerca": {"type": "string",
                              "description": "facoltativo: solo le chat col titolo che contiene queste parole"},
                },
                "required": ["quali"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_presentazione",
            "description": (
                "Crea un file PowerPoint vero, da scaricare. Usala quando l'utente chiede una presentazione, delle "
                "slide o un PowerPoint (e non ti sta chiedendo di lavorare dentro un sito o un programma sul suo "
                "computer). Scrivi tu tutti i contenuti, completi: non lasciare segnaposto."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "titolo": {"type": "string"},
                    "sottotitolo": {"type": "string"},
                    "diapositive": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"titolo": {"type": "string"},
                                           "punti": {"type": "array", "items": {"type": "string"}}},
                            "required": ["titolo", "punti"],
                        },
                    },
                },
                "required": ["titolo", "diapositive"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_file",
            "description": (
                "Crea un file vero da scaricare: documento Word, foglio Excel, PDF, testo, CSV, eventi per il calendario o contatti per la rubrica. Usala quando "
                "l'utente chiede un file, un documento, un PDF, un Word, un foglio di calcolo, una tabella da "
                "scaricare, un curriculum, una lettera, un modulo, un elenco spese ecc. (per le slide usa "
                "crea_presentazione). Scrivi tu tutto il contenuto, completo e curato. I fatti che "
                "l'utente non ha detto (orari, nomi, voti, luoghi, numeri di documenti, servizi e prezzi dell'azienda) non inventarli: lasciali tra parentesi quadre. Word, PDF "
                "e testo: «sezioni» (titolo e testo; righe che iniziano con «- » diventano elenchi) e, se serve, "
                "una «tabella». Excel: «fogli», ognuno con le «righe» (la prima riga sono i nomi delle colonne; "
                "i numeri scrivili come numeri, cosi' si possono sommare). Il PDF scrive solo le lettere dell'Europa "
                "occidentale: per testi in russo, greco, arabo, cinese e simili scegli word. "
                "In Word e PDF, per mettere una foto che sta sul computer dell'utente, scrivi [foto: Immagini/vacanze/1.jpg] in una riga sua o in una casella della tabella: li' va la foto vera. "
                "«calendario» (.ics, si tocca e gli eventi entrano nel calendario del telefono: per turni, partite, lezioni, scadenze, quando il calendario non è collegato) e «contatti» (.vcf, per la rubrica): "
                "una «tabella» con una riga per ogni evento (Titolo, Data gg/mm/aaaa, Inizio, Fine, Luogo, Note, Ripeti «ogni lunedì fino al 30/06/2027», Avviso «1 ora prima») o per ogni contatto "
                "(Nome, Telefono, Email, Azienda, Indirizzo, Compleanno, Note)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "formato": {"type": "string", "enum": ["word", "excel", "pdf", "testo", "csv", "calendario", "contatti"]},
                    "titolo": {"type": "string"},
                    "sezioni": {
                        "type": "array",
                        "items": {"type": "object", "properties": {"titolo": {"type": "string"},
                                                                    "testo": {"type": "string"}}},
                    },
                    "tabella": {"type": "array", "items": {"type": "array", "items": {}},
                                "description": "Righe della tabella, la prima con i nomi delle colonne"},
                    "fogli": {
                        "type": "array",
                        "items": {"type": "object", "properties": {
                            "nome": {"type": "string"},
                            "righe": {"type": "array", "items": {"type": "array", "items": {}}}}},
                    },
                },
                "required": ["formato", "titolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registra_nel_registro",
            "description": (
                "Scrive nel registro personale dell'utente (spese, allenamenti, abitudini, peso, sonno, letture, "
                "ore di lavoro...). Usala quando l'utente ti dice di segnare/registrare/annotare qualcosa da tenere "
                "nel tempo («ho speso 30 euro di benzina», «oggi 5 km di corsa», «segna che peso 72 kg»), o quando "
                "ti manda la foto di uno scontrino o di una fattura e vuole registrarla: leggila tu e metti una "
                "voce per il totale (o una per riga, se lo chiede). Categorie brevi e sempre uguali (spese, "
                "allenamenti, peso...): per le cose da comprare la categoria e' «lista della spesa», una voce per cosa e senza valore; per le spese metti il tipo nella descrizione (benzina, supermercato). Dopo, "
                "conferma in una frase cosa hai registrato."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "voci": {
                        "type": "array",
                        "items": {"type": "object", "properties": {
                            "categoria": {"type": "string"},
                            "descrizione": {"type": "string"},
                            "valore": {"type": "number"},
                            "unita": {"type": "string", "description": "es. €, km, kg, min, ore, pagine"},
                            "data": {"type": "string", "description": "vuota (o «oggi») per oggi, «ieri», oppure AAAA-MM-GG"}},
                            "required": ["categoria"]},
                    },
                },
                "required": ["voci"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_registro",
            "description": (
                "Rilegge il registro personale con totali, medie e confronto tra i mesi. Usala per domande come "
                "«quanto ho speso questo mese?», «come vanno gli allenamenti?», «sto spendendo di piu'?», e prima di "
                "eliminare una voce (ti serve il suo id). Se vedi un andamento interessante (spese in aumento, "
                "allenamenti saltati) dillo tu, in breve."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string"},
                    "da": {"type": "string", "description": "data iniziale AAAA-MM-GG"},
                    "a": {"type": "string", "description": "data finale AAAA-MM-GG"},
                    "cerca": {"type": "string", "description": "parola nella descrizione"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_dal_registro",
            "description": (
                "Elimina voci dal registro: per id (li trovi con leggi_registro) oppure un'intera categoria, ma "
                "SOLO se l'utente ha chiesto esplicitamente di cancellare tutta quella categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ids": {"type": "array", "items": {"type": "string"}},
                    "categoria_intera": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modifica_immagine",
            "description": (
                "Modifica una foto che l'utente ha mandato in questa chat o un'immagine creata prima (togliere o "
                "aggiungere cose, cambiare colori, sfondo, stagione, stile). Parte da quella foto e cambia solo "
                "quello che si chiede: usala invece di genera_immagine quando l'utente vuole cambiare un'immagine "
                "che c'e' gia'. Le istruzioni scrivile chiare e complete (anche in italiano), dicendo cosa tenere uguale."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "istruzioni": {"type": "string", "description": "cosa cambiare, es. «togli il sole, metti un arcobaleno»"},
                    "immagine": {"type": "string", "description": "nome o indirizzo /media/ della foto; vuoto = l'ultima della chat"},
                },
                "required": ["istruzioni"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "genera_immagine",
            "description": (
                "Genera un'immagine a partire da una descrizione e la mostra all'utente. Usala "
                "quando l'utente chiede di creare, generare, disegnare o immaginare un'immagine. "
                "Scrivi la descrizione (prompt) in inglese e MOLTO dettagliata: soggetto con "
                "colori e materiali, luogo, persone/elementi sullo sfondo, ora del giorno e luce, "
                "inquadratura e obiettivo (es. '35mm lens, low angle'), atmosfera. Se l'utente "
                "non chiede un disegno/cartone/illustrazione, descrivi una FOTOGRAFIA realistica. Se chiede "
                "di disegnarla o dipingerla IN PAINT sul suo PC, usa SEMPRE pc_disegna_testo (crea lui l'opera e la "
                "dipinge fedele in Paint, o nel programma da disegno che nomina), anche se chiede un risultato da artista."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "descrizione dettagliata dell'immagine, in inglese"},
                    "formato": {
                        "type": "string",
                        "enum": ["orizzontale", "verticale", "quadrato"],
                        "description": "orizzontale per scene/paesaggi/auto, verticale per ritratti, quadrato altrimenti",
                    },
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "genera_video",
            "description": (
                "Genera un breve video dimensione scelta dall'utente a partire da una descrizione e lo mostra all'utente. "
                "Di norma è UNA immagine animata con movimento di camera (zoom/panoramica), non un "
                "filmato con movimento reale; solo se il server ha un modello video configurato "
                "è un video vero. Va bene per scene e atmosfere. Usala quando l'utente chiede un video o un'animazione. Scrivi il prompt "
                "in inglese e dettagliato, descrivendo UNA scena (soggetto, luogo, luce, atmosfera)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "descrizione dettagliata del video, in inglese"}
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "disegna_schema",
            "description": "Disegna caselle collegate e le mostra in chat come immagine. «albero»: organigramma, albero genealogico, mappa concettuale o mentale (ogni voce dice sotto quale sta). «gantt»: le fasi di un lavoro nel tempo, ognuna con data d'inizio e di fine. Usala sempre per questi, mai genera_immagine né una pagina online.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["albero", "gantt"]},
                    "titolo": {"type": "string"},
                    "voci": {"type": "array", "items": {"type": "object", "properties": {
                        "nome": {"type": "string", "description": "il testo della casella, corto; una coppia di nonni sta in una casella sola: «Gino e Pina»"},
                        "nota": {"type": "string", "description": "seconda riga: il ruolo, l'anno"},
                        "sotto": {"type": "string", "description": "albero: il nome esatto della casella da cui dipende; vuoto per quella in cima"},
                        "inizio": {"type": "string", "description": "gantt: AAAA-MM-GG"}, "fine": {"type": "string", "description": "gantt: AAAA-MM-GG"}}, "required": ["nome"]}},
                },
                "required": ["tipo", "voci"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "disegna_grafico",
            "description": "Disegna un grafico coi numeri dati e lo mostra nella chat come immagine: barre per confrontare, torta per le parti di un totale, linee per l'andamento nel tempo. Usala ogni volta che l'utente chiede un grafico, coi numeri che ha scritto, di un allegato o di una tabella qui sopra. Mai numeri inventati.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["barre", "torta", "linee"]},
                    "titolo": {"type": "string"},
                    "voci": {"type": "array", "items": {"type": "object", "properties": {"nome": {"type": "string"}, "valore": {"type": "number"}}, "required": ["nome", "valore"]}},
                    "unita": {"type": "string", "description": "€, %, kg… vuoto se non c'e'"},
                },
                "required": ["tipo", "voci"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lavora_allegati",
            "description": (
                "Lavora i file che l'utente ha allegato in questa chat e gli dà quelli nuovi: unire PDF e foto in un PDF solo, prendere, togliere o separare pagine, girarle, far pesare meno "
                "un PDF o una foto, cambiare formato a una foto (jpg, png, webp, pdf), ritagliarla, metterla in bianco e nero, farne un collage, metterli in uno zip; numerare le pagine, metterci una scritta o una password (o toglierla), il PDF in Word; specchiare, schiarire, misure in pixel, bordo, GIF, fototessere da stampare; «foglio» sugli Excel e CSV; un Word in PDF. Usala subito, senza chiedere e senza mandarlo su altri siti."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "azione": {"type": "string", "enum": ["unisci", "pagine", "gira", "alleggerisci", "converti", "ritaglia", "bianco_nero", "collage", "zip", "numera", "scritta", "password", "senza_password", "inverti", "sposta", "doppia", "a_meta", "due_per_foglio", "senza_bianche", "testo", "immagini", "com_e", "specchia", "luce", "seppia", "misura", "bordo", "angoli", "gif", "affianca", "fototessere", "senza_dati", "foglio", "word_pdf"]},
                    "file": {"type": "array", "items": {"type": "string"}, "description": "i nomi degli allegati, nell'ordine giusto; vuoto = quelli dell'ultimo messaggio"},
                    "pagine": {"type": "string", "description": "«3-5» un file con quelle; «1-3; 4-6» due file; «2, 7»; «ultima»; vuoto = una per file. Con «gira»: quali girare"},
                    "togli": {"type": "boolean", "description": "true: le pagine dette si tolgono, le altre restano"},
                    "gradi": {"type": "integer", "description": "90 = verso destra, 180, 270 = verso sinistra"},
                    "formato": {"type": "string", "description": "per «converti»: jpg, png, webp, pdf; per «ritaglia»: quadrata, fototessera, verticale, orizzontale o 4:5; per «testo»: word"},
                    "testo": {"type": "string", "description": "per «scritta»; per «foglio» la richiesta corta, coi nomi veri delle colonne: «ordina per Data dal più recente», «totale di Importo per Cliente», «togli i doppioni», «solo Ancona», «un file per Cliente», «grafico di Importo per mese», «in csv»"},
                    "dove": {"type": "string", "description": "«scritta»: alto, basso, centro, traverso; «sposta»: inizio, fine o il numero"},
                    "password": {"type": "string", "description": "solo quella detta dall'utente"},
                    "come": {"type": "string", "enum": ["chiara", "scura", "contrasto", "morbida", "colori", "spenta", "nitida"], "description": "per «luce»"},
                    "largo": {"type": "integer", "description": "per «misura»: pixel"},
                    "alto": {"type": "integer"},
                    "per_cento": {"type": "number"},
                    "colore": {"type": "string", "description": "per «bordo»"},
                    "quanti": {"type": "integer", "description": "parti di «a_meta», o fototessere"},
                    "peso_mb": {"type": "number", "description": "per «alleggerisci»: megabyte da non superare, se l'ha detto"},
                    "lato": {"type": "integer", "description": "per «alleggerisci» di una foto: pixel del lato lungo"},
                    "nome": {"type": "string", "description": "come chiamare il file nuovo, se l'ha detto"},
                },
                "required": ["azione"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_allegato",
            "description": (
                "Rilegge un file che l'utente ha allegato in questa chat, anche in un messaggio vecchio: il testo di "
                "un documento (PDF, Word, Excel, PowerPoint, testo, codice) o la trascrizione di un audio o di un "
                "video. Usala quando ti serve una parte che non hai davanti: il seguito di un file lungo (te lo dice "
                "la nota «Il file continua»), o un allegato di un messaggio precedente. Non serve per le foto."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file": {"type": "string", "description": "l'indirizzo /media/... dell'allegato (o il suo nome)"},
                    "parte": {"type": "integer", "description": "da quale parte leggere: 1, 2, 3... (25.000 caratteri "
                              "l'una; quando puoi reggerle te ne arrivano diverse di fila: il risultato dice da quale "
                              "continuare)"},
                    "cerca": {"type": "string", "description": "parola o frase da trovare nel file, al posto di parte"},
                },
                "required": ["file"],
            },
        },
    },
]


def _strumento(nome: str, descrizione: str, proprieta: dict, richiesti: list[str]) -> dict:
    return {"type": "function", "function": {"name": nome, "description": descrizione, "parameters": {
        "type": "object", "properties": proprieta, "required": richiesti}}}


_PERCORSO = {"type": "string", "description": "percorso del file nel progetto, es. index.html o src/gioco.js"}

# Jack Code: i file del progetto stanno sul server (app/codice.py). Questi strumenti ci sono
# solo nelle chat di un progetto di codice, e solo dal piano Plus in su.
TOOLS_CODICE = [
    _strumento("elenca_file_progetto", "Elenca i file del progetto di codice aperto, con la dimensione.", {}, []),
    _strumento("leggi_file_progetto", "Legge un file del progetto di codice. Leggilo SEMPRE prima di modificarlo.",
               {"percorso": _PERCORSO}, ["percorso"]),
    _strumento("scrivi_file_progetto",
               "Crea un file del progetto o lo riscrive TUTTO con il contenuto dato (file nuovi o riscritture "
               "complete). Per cambiare solo un pezzo di un file esistente usa modifica_file_progetto. Un file che "
               "c'e' gia' si riscrive solo dopo averlo letto, se intanto nessun altro l'ha cambiato.",
               {"percorso": _PERCORSO, "contenuto": {"type": "string", "description": "il contenuto completo del file"}},
               ["percorso", "contenuto"]),
    _strumento("modifica_file_progetto",
               "Sostituisce in un file un pezzo di testo con un altro. «vecchio» deve essere copiato esattamente "
               "dal file e comparire una volta sola (allargalo con le righe vicine se serve).",
               {"percorso": _PERCORSO, "vecchio": {"type": "string", "description": "testo esatto da sostituire"},
                "nuovo": {"type": "string", "description": "testo nuovo"}}, ["percorso", "vecchio", "nuovo"]),
    _strumento("elimina_file_progetto", "Elimina un file del progetto. Solo se l'utente lo vuole o serve davvero.",
               {"percorso": _PERCORSO}, ["percorso"]),
]
_NOMI_CODICE = {t["function"]["name"] for t in TOOLS_CODICE}
MAX_GIRI_CODICE = 18

# Jack Code su un PC collegato: lavora sui file VERI di una cartella di quel computer
# (app/collegamento_pc.py porta le richieste, app/pc_strumenti.py le esegue sul PC).
_PERCORSO_PC = {"type": "string", "description": "percorso relativo alla cartella della sessione, es. src/app.js ('' = la cartella stessa)"}
TOOLS_PC = [
    _strumento("elenca_cartella", "Elenca file e sottocartelle di una cartella del progetto sul PC, con le dimensioni.",
               {"percorso": _PERCORSO_PC}, []),
    _strumento("leggi_file", "Legge un file del progetto sul PC (con i numeri di riga). Leggilo SEMPRE prima di "
               "modificarlo. Per file lunghi indica le righe da/a.",
               {"percorso": _PERCORSO_PC, "da": {"type": "integer", "description": "prima riga (facoltativa)"},
                "a": {"type": "integer", "description": "ultima riga (facoltativa)"}}, ["percorso"]),
    _strumento("cerca_file", "Cerca file e cartelle per nome (anche con * e ?) dentro la cartella del progetto.",
               {"nome": {"type": "string", "description": "nome o parte del nome, es. login o *.css"}}, ["nome"]),
    _strumento("cerca_nel_codice", "Cerca un testo dentro i file del progetto (come grep): ritorna file, riga e testo.",
               {"testo": {"type": "string", "description": "testo da cercare (maiuscole indifferenti)"},
                "estensione": {"type": "string", "description": "facoltativa, es. py o js"}}, ["testo"]),
    _strumento("scrivi_file", "Crea un file sul PC o lo riscrive TUTTO con il contenuto dato. Per cambiare un pezzo di "
               "un file esistente usa modifica_file. Un file che c'e' gia' si riscrive solo dopo averlo letto tutto, se "
               "intanto nessun altro (un'altra chat, l'utente) l'ha cambiato. Prima, Jack ne salva una copia.",
               {"percorso": _PERCORSO_PC, "contenuto": {"type": "string", "description": "il contenuto completo del file"}},
               ["percorso", "contenuto"]),
    _strumento("modifica_file", "Sostituisce in un file del PC un pezzo di testo con un altro. «vecchio» va copiato "
               "esattamente dal file (senza i numeri di riga) e deve comparire una volta sola: allargalo con le "
               "righe vicine se serve. Con tutte=true sostituisce ogni occorrenza.",
               {"percorso": _PERCORSO_PC, "vecchio": {"type": "string", "description": "testo esatto da sostituire"},
                "nuovo": {"type": "string", "description": "testo nuovo"},
                "tutte": {"type": "boolean", "description": "sostituisci tutte le occorrenze"}},
               ["percorso", "vecchio", "nuovo"]),
    _strumento("elimina_file", "Elimina un file o una cartella del progetto (finisce tra le copie di Jack, si puo' "
               "recuperare). Solo se l'utente lo vuole o serve davvero.", {"percorso": _PERCORSO_PC}, ["percorso"]),
    _strumento("ripristina_file", "Annulla l'ultima modifica fatta in questa chat a un file: lo riporta com'era (o lo "
               "toglie se l'aveva creato Jack, o lo rimette se l'aveva eliminato, anche una cartella). Richiamato, torna "
               "indietro ancora di una.",
               {"percorso": _PERCORSO_PC,
                "anche_altri": {"type": "boolean", "description": "true SOLO se l'utente accetta di perdere anche le "
                                "modifiche fatte dopo da altre chat o da lui"}}, ["percorso"]),
    _strumento("esegui_comando", "Esegue un comando nella cartella del progetto sul PC (test, build, git, installare "
               "pacchetti, avviare uno script che finisce). Parte SEMPRE dalla cartella principale (un cd di un comando "
               "prima non vale): per lavorare in una sottocartella usa «cd sottocartella && ...» o i suoi percorsi. Se serve il permesso lo decide la modalita': spiega in "
               "«perche'» a cosa serve. Un comando che non finisce (un server, npm run dev, un watcher) va con «sottofondo»: resta "
               "acceso mentre tu continui, e ti dice il suo numero e l'indirizzo da aprire con pc_browser_apri (quando finisce riparti da solo); senza, si ferma dopo 2 minuti. "
               "Un programma che chiede di scrivere (input) provalo passandogli le risposte in «ingresso».",
               {"comando": {"type": "string", "description": "il comando, es. npm test o python main.py"},
                "ingresso": {"type": "string", "description": "facoltativo: cio' che l'utente scriverebbe al programma, "
                             "una risposta per riga (es. per un gioco le mosse: «5\\n1\\n9\\nn»)"},
                "perche": {"type": "string", "description": "in poche parole, a cosa serve (lo legge l'utente)"},
                "secondi": {"type": "integer", "description": "tempo massimo, da 5 a 120 (predefinito 60)"},
                "sottofondo": {"type": "boolean", "description": "true = resta acceso (server, watcher, lavori lunghi)"}},
               ["comando", "perche"]),
    _strumento("programma_acceso", "I programmi accesi in sottofondo da esegui_comando in questa sessione: leggi le ultime scritte (gli "
               "errori di un server si vedono li'), rispondi a uno che fa una domanda, o fermalo. Senza numero: l'elenco.",
               {"azione": {"type": "string", "enum": ["elenco", "leggi", "scrivi", "ferma"]}, "numero": {"type": "integer"},
                "testo": {"type": "string", "description": "solo per scrivi"}}, ["azione"]),
    _strumento("mostra_anteprima", "Apre una pagina HTML della cartella nel pannello «Anteprima» accanto alla chat "
               "(l'utente la vede subito, si aggiorna da sola quando cambi i file).",
               {"percorso": {"type": "string", "description": "pagina da mostrare, relativa alla cartella (es. index.html)"}},
               ["percorso"]),
    _strumento("mostra_sezione", "Apre una sezione del pannello accanto alla chat: modifiche (che cosa e' cambiato nei file), terminale "
               "(con «numero» le scritte di quel programma in sottofondo), attivita (i programmi accesi), browser (il tuo), file. Usalo "
               "quando l'utente vuole vedere, o quando la cosa da guardare e' li' (un errore nel terminale).",
               {"sezione": {"type": "string", "enum": ["modifiche", "terminale", "attivita", "browser", "file"]},
                "numero": {"type": "integer", "description": "solo per terminale: il programma"}}, ["sezione"]),
    _strumento("mostra_nell_editor", "Apre un file della cartella nell'editor accanto alla chat (codice, file e "
               "terminale per avviarlo). Usalo quando l'utente vuole vedere il programma che hai scritto.",
               {"percorso": _PERCORSO_PC}, ["percorso"]),
]
_NOMI_PC = {t["function"]["name"] for t in TOOLS_PC}
MAX_GIRI_PC = 50
MAX_GIRI_PC_PROVA = 20   # chi prova Plus prima che si venda (crediti «plus_prova»): ogni passo e' una risposta delle AI gratuite, che sono di tutti

# Jack usa il computer come una persona: guarda lo schermo, clicca, scrive. Si vede (una scheda
# in alto a destra sul PC) e si ferma dal suo pulsante, con Esc o con lo Stop in chat (app/pc_schermo.py).
_SPIEGA = {"type": "string", "description": "in poche parole cosa fai e perche' (la legge l'utente sul PC)"}
_DETTAGLIO_DISEGNO = {"type": "string", "enum": ["alto", "medio", "basso", "massimo"],
                      "description": "lascialo VUOTO, a meno che l'utente l'abbia detto con parole sue (identica = alto, veloce = "
                                     "basso, massimo dettaglio = massimo). Non sceglierlo mai tu e non chiederlo: si parte "
                                     "con «identica alla foto» e intanto l'app glielo chiede coi pulsanti."}
_DOVE_DISEGNO = {"type": "string", "description": "il programma, SOLO se l'utente ne nomina uno diverso da Paint: GIMP, Krita, Photoshop, paint.net, Excalidraw (la lavagna nel browser)… Jack lo apre da solo, "
                 "sceglie pennello e colori e ci disegna. Vuoto = Paint su Windows; su Mac e Linux un programma da disegno che c'e'"}
_TITOLO_DISEGNO = {"type": "string", "description": "cosa si vede, in 2-5 parole precise (es. «Vespa 50 Special bianca», «Tramonto "
                   "sul mare»): diventa il nome del file se l'utente lo salva"}
_MI_ASPETTO = {"type": "string", "description": "la parola o la scritta ESATTA che comparira' se il gesto riesce (es. «Salva con nome»): "
               "l'app la cerca e ti dice se c'e'. Vuoto se non lo sai"}
_QUALE_SCHERMO = {"type": "integer", "description": "facoltativo, solo se il PC ha piu' schermi: 1 = il principale, 2, 3... "
                  "Senza: quello dove c'e' la finestra in primo piano"}

# Il browser di Jack (app/pc_browser.py): una finestra sua sul PC, comandata da dentro, SENZA il mouse vero.
_MANO_BROWSER = {"type": "integer", "description": "quale mano (1, 2, 3...): ogni mano ha la sua finestra e la sua "
                 "freccia colorata. Per piu' siti INSIEME usa mani diverse e chiama gli strumenti delle mani nello "
                 "stesso passaggio: lavorano in parallelo. Senza: 1."}
TOOLS_BROWSER = [
    _strumento("pc_browser_apri", "Apre un sito (o una ricerca, se scrivi parole) nel BROWSER DI JACK sul PC, con un profilo suo e "
               "SENZA muovere il mouse dell'utente. E' il modo migliore per cercare, leggere, confrontare e compilare moduli sui siti, "
               "anche piu' siti insieme (una mano per sito, finestre affiancate). Ti risponde con l'elenco numerato di "
               "link, pulsanti e campi della pagina; all'avviso dei cookie ha gia' detto di no. Gli accessi (Gmail, Amazon...) li fa l'utente la prima volta in "
               "quella finestra, poi restano; per le app e i siti dove l'utente e' gia' dentro nel suo browser (WhatsApp "
               "Web...) usa pc_apri. Va bene anche per provare il programma che stai scrivendo (localhost:3000): ti dice anche i suoi "
               "errori nascosti.",
               {"url": {"type": "string", "description": "indirizzo del sito, oppure parole da cercare"},
                "mano": _MANO_BROWSER,
                "misura": {"type": "string", "enum": ["computer", "telefono", "tablet"], "description": "facoltativo: per vedere come viene la "
                           "pagina che stai scrivendo su un telefono"},
                "etichetta": {"type": "string", "description": "facoltativo: il nome breve sulla freccia (es. «Ryanair»)"},
                "mi_aspetto": _MI_ASPETTO, "spiegazione": _SPIEGA}, ["url"]),
    _strumento("pc_browser_elementi", "Rilegge link, pulsanti e campi della pagina di una mano o, se non ne hai aperte, di quella che l'utente ha "
               "davanti nel Browser accanto alla chat (numerati, col loro stato: spuntata, spento, contiene…): poi clicchi e scrivi li'. Con «cerca» "
               "solo quelli che contengono quel testo, in tutta la pagina anche piu' giu'.",
               {"mano": _MANO_BROWSER, "cerca": {"type": "string"}}, []),
    _strumento("pc_browser_leggi", "Il TESTO della pagina di una mano, o di quella che ha davanti l'utente (prezzi, articoli, risultati, tabelle, PDF).",
               {"mano": _MANO_BROWSER, "cerca": {"type": "string", "description": "facoltativo: solo i punti della pagina che ne parlano "
                "(piu' veloce, su una pagina lunga)"},
                "parte": {"type": "integer", "description": "facoltativo: 2, 3... per il seguito di una pagina lunga"},
                "rete": {"type": "boolean", "description": "true = solo per il programma che stai provando (localhost): invece del testo, le sue "
                         "richieste di rete con risposte ed errori"},
                "controlla": {"type": "boolean", "description": "true = solo localhost: che cosa non va nella pagina su computer e su telefono"}}, []),
    _strumento("pc_browser_clicca", "Clicca un link, pulsante, casella o campo dell'ULTIMO elenco di quella mano: «numero» e' il "
               "numero a sinistra, «nome» il testo dopo i due punti (se il numero non lo sai basta il nome esatto). Aspetta che la "
               "pagina finisca e ti dice che cosa e' cambiato (CONTROLLO) o che il clic e' andato a vuoto. Non clicca mai "
               "pulsanti che pagano o comprano: arrivato li', lascia il clic all'utente.",
               {"mano": _MANO_BROWSER, "numero": {"type": "integer"}, "nome": {"type": "string"},
                "x": {"type": "integer", "description": "solo al posto di «numero»: il punto dato da pc_browser_guarda"}, "y": {"type": "integer"},
                "doppio": {"type": "boolean"}, "mi_aspetto": _MI_ASPETTO, "spiegazione": _SPIEGA}, ["nome"]),
    _strumento("pc_browser_scrivi", "Scrive in un campo della pagina di una mano: con «numero» e «nome» clicca prima il campo "
               "giusto. Vale anche per i menu a tendina (in «testo» la voce da scegliere), le date (25/12/2026) e gli orari (14:30). Con «sostituisci» cancella "
               "prima quello che c'e'; con «invio» preme Invio alla fine. Ti dice che cosa contiene il campo dopo. Non scrive password.",
               {"mano": _MANO_BROWSER, "testo": {"type": "string"}, "numero": {"type": "integer"},
                "nome": {"type": "string"}, "sostituisci": {"type": "boolean"}, "invio": {"type": "boolean"},
                "file": {"type": "string", "description": "solo per caricare un file del PC in un «campo file»: il percorso completo "
                         "(l'app chiede la conferma all'utente)"},
                "mi_aspetto": _MI_ASPETTO, "spiegazione": _SPIEGA}, ["testo"]),
    _strumento("pc_browser_tasti", "Preme un tasto nella pagina di una mano: invio, esc, tab, giu, su, sinistra, destra, "
               "backspace, spazio, pagina giu, ctrl+a... e «indietro», «avanti», «ricarica» come i pulsanti del browser.",
               {"mano": _MANO_BROWSER, "tasti": {"type": "string"}, "mi_aspetto": _MI_ASPETTO, "spiegazione": _SPIEGA}, ["tasti"]),
    _strumento("pc_browser_copia", "Copia una CHIAVE, un codice o un token dalla pagina di una mano: il pulsante «Copia» accanto, o il campo che lo contiene. Resta "
               "sul PC: tu non lo vedi e non lo devi mai scrivere. Poi pc_browser_incolla.",
               {"mano": _MANO_BROWSER, "numero": {"type": "integer"}, "nome": {"type": "string"}}, ["nome"]),
    _strumento("pc_browser_incolla", "Incolla quello preso con pc_browser_copia in un campo della pagina di una mano, anche di un altro sito (l'app chiede la "
               "conferma all'utente).",
               {"mano": _MANO_BROWSER, "numero": {"type": "integer"}, "nome": {"type": "string"}, "spiegazione": _SPIEGA}, ["nome"]),
    _strumento("pc_browser_scorri", "Scorre la pagina di una mano. Per trovare una cosa precisa e' piu' veloce pc_browser_elementi (o "
               "pc_browser_leggi) con «cerca», che guarda in tutta la pagina.",
               {"mano": _MANO_BROWSER, "direzione": {"type": "string", "description": "su, giu, cima o fondo"},
                "quantita": {"type": "integer"}}, ["direzione"]),
    _strumento("pc_browser_guarda", "LENTA (circa 20 secondi): la foto della pagina di una mano, descritta da un altro modello, coi punti "
               "[x,y] da dare a pc_browser_clicca. Solo per quello che non e' scritto: mappe, grafici, disegni, giochi, immagini.",
               {"mano": _MANO_BROWSER, "domanda": {"type": "string", "description": "cosa vuoi sapere di preciso"}}, []),
    _strumento("pc_mostra_dove", "Per un passo che nella pagina del browser di Jack puo' fare SOLO l'utente (entrare col suo account, un codice, un pagamento), o quando chiede lui dove cliccare: un "
               "riquadro sul posto giusto, un passo alla volta. Quello che puoi cliccare, scrivere o cercare tu fallo tu, con gli altri strumenti. Una chiamata per tutto: poi ricevi com'e' andata e la pagina di adesso.",
               {"obiettivo": {"type": "string", "description": "che cosa deve riuscire a fare, es. «cambiare la password»"},
                "url": {"type": "string", "description": "facoltativo: il sito, se non e' gia' aperto"}, "mano": _MANO_BROWSER}, ["obiettivo"]),
    _strumento("pc_browser_chiudi", "Chiude la finestra di una mano: se l'utente chiede di chiuderla, o se le mani sono finite. "
               "A lavoro finito non serve, ci pensa l'app.", {"mano": _MANO_BROWSER}, []),
]
TOOLS_PASSI = [
    _strumento("pc_passi", "Fa PIU' GESTI DI FILA in una volta sola, molto piu' in fretta che uno alla volta: usalo OGNI VOLTA che sai "
               "gia' i prossimi due o piu' gesti (riempire un modulo, aprire un menu e scegliere la voce, spuntare piu' caselle, cercare e "
               "premere Invio, aspettare che una cosa finisca e poi andare avanti). Il PC li fa in ordine e controlla dopo ognuno: se uno non "
               "riesce, o non si vede quello che ti aspetti, si ferma li' e ti dice quali ha fatto. Alla fine ricevi l'elenco di quello che "
               "c'e' adesso. Non per mandare messaggi, caricare file o pagare.",
               {"dove": {"type": "string", "enum": ["browser", "schermo"], "description": "browser = il browser di Jack (come pc_browser_*); "
                         "schermo = i programmi e le finestre dell'utente"},
                "mano": {"type": "integer", "description": "solo nel browser: quale mano (senza: 1)"},
                "passi": passi_pc.GESTI, "spiegazione": _SPIEGA}, ["dove", "passi"]),
    _strumento("pc_ognuno", "Fa LA STESSA COSA PER TANTE VOCI in una chiamata sola, senza saltarne nessuna. «leggi»: apre una per una le voci dell'elenco che hai davanti "
               "(anche su piu' pagine) e ti da' quello che c'e' scritto in ognuna: usalo SEMPRE per confrontare, trovare quella giusta fra tante o raccogliere un dato da tutte. "
               "«compila»: registra tante righe nello stesso modulo, una dopo l'altra (clienti, letture, spese, turni), e si ferma alla prima che non va.",
               {"dove": {"type": "string", "enum": ["browser", "schermo"], "description": "browser = il browser di Jack; schermo = i programmi dell'utente"},
                "fai": {"type": "string", "enum": ["leggi", "compila"]},
                "voci": {"type": "array", "items": {"type": "string"}, "description": "leggi: i nomi da aprire, come nell'elenco; una parola sola (es. «Rifugio») li prende tutti; senza, li trova da solo"},
                "righe": {"type": "array", "items": {"type": "object"}, "description": "compila: una per registrazione, coi nomi dei campi come si leggono, es. {\"Interno\": \"6\", \"Metri cubi\": \"118\"}"},
                "pulsante": {"type": "string", "description": "compila: il pulsante che registra, es. «Registra lettura»"},
                "apri": {"type": "string", "description": "facoltativo: il pulsante o la voce di menu che ogni volta apre il modulo, o la scheda della riga"},
                "mano": {"type": "integer", "description": "solo nel browser: quale mano (senza: 1)"}, "spiegazione": _SPIEGA}, ["dove", "fai"]),
]
_NOMI_BROWSER = {t["function"]["name"] for t in TOOLS_BROWSER} | {"pc_browser_aspetta"}  # «aspetta» si chiede solo dentro pc_passi

_AZIONI_SCHERMO = {**{n: n.replace("pc_browser_", "browser_") for n in _NOMI_BROWSER},"pc_guarda_schermo": "schermo_guarda", "pc_leggi_schermo": "schermo_testo", "pc_finestra_leggi": "schermo_finestra_leggi",
                   "pc_finestra_usa": "schermo_finestra_usa", "pc_elementi": "schermo_elementi",
                   "pc_clicca_elemento": "schermo_clicca_elemento", "pc_clicca": "schermo_clicca",
                   "pc_scrivi_testo": "schermo_scrivi_testo", "pc_premi_tasti": "schermo_premi_tasti",
                   "pc_scorri": "schermo_scorri", "pc_apri": "schermo_apri", "pc_finestre": "schermo_finestre",
                   "pc_trascina": "schermo_trascina", "pc_disegna_foto": "schermo_disegna", "pc_chiudi": "schermo_chiudi",
                   "pc_disegna_testo": "schermo_disegna", "pc_foto_schermo": "schermo_guarda",
                   "pc_salva_disegni": "schermo_salva_disegni", "pc_aspetta": "schermo_aspetta"}
# Ogni strumento dello schermo puo' scegliere il PC (se l'utente ne ha piu' d'uno).
_PC_SCELTA = {"type": "string", "description": "facoltativo: il nome del PC (es. PC1, PC2); senza, quello della "
              "sessione o l'unico acceso"}

# Mandare un messaggio a qualcuno non si fa mai senza che l'utente veda a chi e cosa (vedi _invio_a_qualcuno).
_MANDA_A = {"type": "string", "description": "SOLO se questa azione MANDA un messaggio, una mail o un post a qualcuno "
            "(Invio nella chat, pulsante Invia/Pubblica): a chi e dove, es. «Babbo su WhatsApp». L'app mostra "
            "all'utente destinatario e testo e lo manda solo se conferma."}

# Pieno controllo dei PC dell'utente da Jack Code: impostazioni e comandi, su qualunque PC acceso.
TOOLS_SISTEMA = [
    _strumento("pc_impostazioni", "Cambia o legge un'impostazione di un PC dell'utente, direttamente e in un attimo, senza aprire le Impostazioni: "
               "luminosita', volume, muto, batteria; tema (chiaro o scuro di tutto il computer); sfondo del desktop; schermo_si_spegne (dopo "
               "quanto lo schermo si spegne DA SOLO, o mai); pc_si_sospende (dopo quanto il computer va in sospensione da solo, o mai); blocca (adesso); "
               "disco (quanto spazio libero c'e'); computer (che PC e': come si chiama, sistema e versione, processore, memoria RAM, scheda video, da quanto e' acceso); "
               "avvio (i programmi che si aprono da soli all'accensione: quali sono, toglierne uno, rimetterlo); mouse: doppio_clic (quanto tempo aspetta fra i due clic), velocita_mouse, "
               "grandezza_freccia, mano_mouse (per mancini); cartelle: estensioni_file (.pdf, .jpg nei nomi) e file_nascosti; cronologia_appunti (Windows si ricorda anche le cose copiate prima); "
               "spegni_schermo (lo spegne ADESSO: non serve a non farlo spegnere). Risponde con quello che ha riletto dopo.",
               {"pc": _PC_SCELTA,
                "cosa": {"type": "string", "enum": ["luminosita", "volume", "muto", "batteria", "disco", "computer", "tema", "sfondo", "schermo_si_spegne", "pc_si_sospende",
                                                    "avvio", "doppio_clic", "velocita_mouse", "grandezza_freccia", "mano_mouse", "estensioni_file", "file_nascosti", "cronologia_appunti", "blocca", "spegni_schermo"]},
                "valore": {"type": "string", "description": "vuoto = leggi com'e' adesso. luminosita'/volume: 0-100 oppure +10 / -10 («un po'»). muto: «si» "
                           "(predefinito) silenzia, «no» riaccende. tema: «scuro» o «chiaro». sfondo: la foto, col nome o il percorso («Immagini/mare.jpg»). "
                           "schermo_si_spegne e pc_si_sospende: «mai», «10 minuti», e se serve «in carica» o «a batteria» («mai in carica»). disco: la lettera, vuoto = tutti. computer: vuoto, «ip», «seriale». cronologia_appunti: «accendi», «spegni». avvio: «togli Spotify», «metti Spotify», vuoto = quali sono. doppio_clic e velocita_mouse: «piu' lento», «piu' veloce», «normale». grandezza_freccia: «piu' grande». mano_mouse: «mancino», «destro». estensioni_file e file_nascosti: «mostra», «nascondi»"},
                "spiegazione": _SPIEGA}, ["cosa"]),
    _strumento("pc_comando", "Esegue un comando su un PC dell'utente partendo dalla sua cartella utente (non da una "
               "cartella di progetto): per gestire il computer (programmi, processi, rete). Per i file e le cartelle dell'utente "
               "usa pc_file_leggi e pc_file_cambia: piu' veloci e senza domande. "
               "Su Windows gira in cmd.exe (per PowerShell: powershell -Command \"...\"). Per i comandi nella cartella "
               "della sessione usa esegui_comando, se c'e'.",
               {"pc": _PC_SCELTA, "comando": {"type": "string"},
                "perche": {"type": "string", "description": "in poche parole a cosa serve (lo legge l'utente)"},
                "secondi": {"type": "integer", "description": "tempo massimo (predefinito 60)"}}, ["comando"]),
    # I file dell'utente (app/file_pc.py sul PC, ai_router._esegui_file qui)
    _strumento("pc_file_leggi", "Guarda tra i FILE DELL'UTENTE sul suo PC, senza mouse: elenca una cartella, cerca un file sapendo solo qualche "
               "parola del nome o di quello che c'e' scritto dentro, leggi che cosa c'e' scritto (anche PDF, Word, Excel, PowerPoint, e le foto di scontrini e documenti, le schermate salvate, le scansioni), confronta due cartelle con quelle dentro (che cosa manca, che cosa e' diverso). Le cartelle si dicono per nome: Desktop, "
               "Download, Documenti, Immagini, Musica, Video, o «Desktop/Fatture». Usalo al posto di Esplora file e dei comandi.",
               {"pc": _PC_SCELTA, "azione": {"type": "string", "enum": ["elenca", "cerca", "leggi", "confronta"]},
                "cartella": {"type": "string", "description": "dove guardare; per «cerca» si puo' lasciare vuota: guarda dappertutto"},
                "con": {"type": "string", "description": "confronta: l'altra cartella"},
                "cerca": {"type": "string", "description": "cerca: parole del nome («contratto affitto»), o scritte dentro («garanzia caldaia»), o «*.pdf»; elenca: solo quelli cosi'; "
                          "leggi: solo i punti del testo che ne parlano"},
                "file": {"type": "string", "description": "leggi: il nome o il percorso del file. Piu' d'uno si leggono in UN colpo (fino a 12): «*.pdf» con la sua «cartella», o i nomi separati da «;»"},
                "ordina": {"type": "string", "enum": ["nome", "recenti", "data", "grandezza"]},
                "parte": {"type": "integer", "description": "leggi: il seguito di un testo lungo (2, 3...)"},
                "spiegazione": _SPIEGA}, ["azione"]),
    _strumento("pc_file_cambia", "Mette a posto i FILE DELL'UTENTE sul suo PC, senza mouse e TUTTI IN UN COLPO: sposta, copia, rinomina, comprimi "
               "(zip), estrai (uno zip, o gli allegati delle mail salvate: .eml, .msg), cestina, scrivi (un file di testo nuovo; con «in_fondo» aggiunge righe a uno che c'e' gia', anche un Word, con l'aspetto di quelle accanto), cambia_testo (dentro a un file che c'e' gia', anche Word, Excel, PowerPoint: «cerca» = le parole com'e' "
               "scritto adesso, «testo» = come devono diventare; il resto del file non si tocca; «togli»: true le toglie, e se era una riga intera va via la riga), sposta_righe (righe intere dentro a un testo o a un Word: «righe» = [{\"riga\": \"Rosa\", \"sotto\": "
               "\"GIALLI\"}], TUTTE in una chiamata; al posto di «sotto» anche «dopo», «prima» o «scambia_con» = un'altra riga; con «ordina»: \"nome\", \"data\" o \"nome, al contrario\" mette in ordine quelle di «sotto»), crea_cartella, stampa (foto, PDF, testi: su carta o in un PDF, senza aprire "
               "nessuna finestra), converti (foto e immagini in un altro formato, anche le HEIC dell'iPhone, o piu' piccole con «lato»; un Word, Excel o PowerPoint in PDF; un PDF in immagini, o in un PDF piu' leggero: l'originale resta), "
               "traduci, correggi o riscrivi (le parole di un documento, che d'aspetto resta com'era: Word, PowerPoint, Excel, LibreOffice, testi; le fa l'app, in un file nuovo; «testo» = in che lingua, o come), "
               "unisci (piu' PDF, o foto e PDF, in un PDF solo, nell'ordine di «file»; «in» = «Desktop/nome.pdf»), "
               "dividi (un PDF in pagine singole, o solo certe «pagine»; con «togli» tutte tranne quelle; con «gira» le raddrizza; l'originale resta), "
               "annulla (rimette com'era l'ultima cosa fatta in questa chat), ripristina (riprende dal Cestino quello che l'utente ha buttato e lo rimette dov'era: «file» = le parole del suo nome; senza «file» "
               "dice che cosa c'e' nel Cestino). Per dividere i file in una cartella per ogni anno, mese o tipo: sposta con «per». Per buttare i doppioni: cestina con «file»: [\"doppioni\"]. "
               "Una chiamata sola con tutti i file, mai uno per volta. Non sovrascrive niente e non cancella per sempre; risponde con quello che ha "
               "fatto davvero, gia' controllato.",
               {"pc": _PC_SCELTA, "azione": {"type": "string", "enum": ["sposta", "copia", "rinomina", "comprimi", "estrai", "cestina", "scrivi", "cambia_testo", "sposta_righe",
                                                                        "crea_cartella", "stampa", "converti", "traduci", "correggi", "riscrivi", "unisci", "dividi", "annulla", "ripristina"]},
                "file": {"type": "array", "items": {"type": "string"}, "description": "quali: i nomi, o un gruppo («*.pdf», «*.jpg»), o una cartella intera"},
                "cartella": {"type": "string", "description": "dove stanno adesso (Desktop, Download, «Immagini/Mare»...)"},
                "in": {"type": "string", "description": "dove metterli, o dove aprire lo zip («Desktop/Fatture»): se la cartella non c'e' la crea. Per comprimi anche il nome "
                       "dello zip («Desktop/foto.zip»)"},
                "per": {"type": "string", "enum": ["anno", "mese", "giorno", "tipo", "formato", "iniziale"], "description": "sposta o copia: una cartella per ogni anno, mese, tipo…: le crea e le riempie da solo"},
                "stesse_cartelle": {"type": "boolean", "description": "sposta o copia: true = ognuno in «in» nella stessa sottocartella che ha in «cartella»; quello che c'e' gia' non si tocca"},
                "cerca": {"type": "string", "description": "cambia_testo: le parole da cambiare, come sono scritte adesso nel file; scrivi: le parole della riga dopo cui aggiungere «testo»"},
                "pagine": {"type": "string", "description": "dividi: quali, es. «3-5», «2, 7», «ultima», «1-3; 4-6» (due file), «ogni 2»; vuoto = un file per ogni pagina"},
                "gira": {"type": "string", "enum": ["90", "180", "270"], "description": "dividi un PDF, o converti una foto: la gira (90 = verso destra). Una foto storta: converti con «gira», il verso giusto lo controlla l'app"},
                "nomi": {"type": "array", "items": {"type": "string"}, "description": "rinomina: i nomi nuovi nello stesso ordine di «file», oppure uno "
                         "solo con {n} per numerarli tutti («Sardegna {n}»); comprimi: come si chiamano dentro allo zip"},
                "ordina": {"type": "string", "enum": ["nome", "data", "recenti", "grandezza"], "description": "in che ordine numerarli (data = dal piu' vecchio)"},
                "testo": {"type": "string", "description": "scrivi: il testo del file; cambia_testo: come devono diventare quelle parole; traduci: «in inglese»; riscrivi: come («piu' formale»)"},
                "righe": {"type": "array", "items": {"type": "object"}, "description": "sposta_righe: quali righe, e sotto a quale titolo vanno"},
                "sotto": {"type": "string", "description": "sposta_righe con «ordina»: il titolo del gruppo"},
                "togli": {"type": "boolean", "description": "cambia_testo: true per togliere quelle parole e basta; dividi: true per togliere quelle pagine"},
                "in_fondo": {"type": "boolean", "description": "scrivi: true per aggiungere «testo» in fondo a un file che c'e' gia' (anche Word); il resto non si tocca"},
                "in_cima": {"type": "boolean", "description": "scrivi: true per aggiungerlo in cima"},
                "sostituisci": {"type": "boolean", "description": "scrivi: true solo se l'utente vuole cambiare il file che c'e' gia'"},
                "formato": {"type": "string", "description": "converti: jpg, png, webp, gif, bmp, tiff, ico o pdf"},
                "lato": {"type": "integer", "description": "converti, comprimi: il lato piu' lungo in pixel, per rimpicciolire (per una mail 1600)"},
                "peso": {"type": "string", "description": "converti un PDF in PDF: quanti megabyte al massimo"},
                "stampante": {"type": "string", "description": "stampa: quale (vuoto = la predefinita). «pdf» = ne fa un PDF, in «in» col nome in «nomi»"},
                "copie": {"type": "integer"},
                "per_foglio": {"type": "integer", "description": "stampa: quante foto su un foglio (1, 2, 4, 6, 9)"},
                "bianco_nero": {"type": "boolean"},
                "spiegazione": _SPIEGA}, ["azione"]),
    _strumento("pc_foglio", "Lavora DENTRO a un FOGLIO EXCEL dell'utente (.xlsx) che c'e' gia', senza aprirlo e senza rifarlo: colori, formule e grafici restano com'erano, e i totali si aggiornano da soli. Se il foglio "
               "c'e' gia' usa questo, mai crea_file. «che»: aggiungi (righe nuove: «righe» = [{colonna: valore}], in fondo ai dati e prima dei totali); compila (tante caselle insieme: «righe» = [{la colonna che dice quale "
               "riga: com'e' scritto li', colonna da riempire: valore}], TUTTE le righe in una chiamata sola); scrivi (una casella, o lo stesso cambio su piu' righe: «quale» = le parole della riga, «colonna», «valore»; "
               "per alzare o abbassare dei numeri il valore e' «+2», «-1,50», «+10%», con «tutte»: true e, se serve, «tranne»); togli (le righe di «quale»); colonna (una nuova: «nome_colonna» e «valori», uno per riga o "
               "una formula coi nomi delle colonne, =Quantità*Prezzo); foglio (una linguetta nuova in questo file: «foglio» = il suo nome, «righe»; uguale a un'altra, con le sue voci e formule e le caselle vuote: «uguale_a»); grafico (li' dentro, accanto ai dati: «tipo», «valori» = le colonne dei numeri, «nomi» = quella dei mesi o delle voci); ordina (per «colonna»); scritta (una frase o un titolo fuori dalla tabella, senza coprire niente: «valore» = la frase, «dove» = in cima o in fondo); colora (evidenzia senza cambiare quello che c'e' scritto: «colore», e «quale» = le righe, anche [\"riga 7\", \"riga 9\"], «colonna» o «casella»); guarda (com'e' fatto: fogli, colonne, righe, totali).",
               {"pc": _PC_SCELTA, "file": {"type": "string", "description": "quale foglio, col percorso («Documenti/cassa.xlsx»)"},
                "che": {"type": "string", "enum": ["guarda", "aggiungi", "compila", "scrivi", "togli", "colonna", "foglio", "grafico", "ordina", "scritta", "colora"]},
                "foglio": {"type": "string", "description": "il nome della linguetta, se ce n'e' piu' d'una"},
                "righe": {"type": "array", "items": {"type": "object"}, "description": "aggiungi, compila, foglio: una per riga, {nome della colonna: valore}"},
                "uguale_a": {"type": "string", "description": "foglio: la linguetta da copiare («2026»), senza «righe»"},
                "resta": {"type": "string", "enum": ["voci", "nomi", "tutto"], "description": "con «uguale_a»: voci = restano le voci e le formule, i numeri no; nomi = solo le colonne e le formule; tutto = una copia"},
                "quale": {"type": "string", "description": "scrivi, togli: le parole che stanno scritte nella riga («Rossi»), o in tutte quelle da cambiare («torte intere»)"},
                "tranne": {"type": "string", "description": "le parole delle righe da lasciare com'erano («senza glutine»)"},
                "colonna": {"type": "string", "description": "scrivi: quale cambiare; ordina: per quale"},
                "valore": {"type": "string", "description": "scrivi: quello che ci va; «+2», «-10%» partono dal numero che c'e'"},
                "casella": {"type": "string", "description": "scrivi: «B7», al posto di «quale» e «colonna»; grafico: dove, solo se l'utente lo dice"},
                "tutte": {"type": "boolean", "description": "scrivi, togli: true se le righe sono piu' d'una"},
                "nome_colonna": {"type": "string"}, "valori": {"type": "string", "description": "colonna: la formula («=Quantità*Prezzo»), o un elenco di valori, uno per riga; grafico: i nomi delle colonne dei numeri («Entrate, Uscite»)"},
                "tipo": {"type": "string", "enum": ["colonne", "barre", "linee", "torta"], "description": "grafico"}, "nomi": {"type": "string", "description": "grafico: la colonna che va sotto («Mese»)"}, "titolo": {"type": "string", "description": "grafico"},
                "al_contrario": {"type": "boolean", "description": "ordina: dal piu' grande, o dalla Z"},
                "dove": {"type": "string", "enum": ["in cima", "in fondo"], "description": "scritta"},
                "colore": {"type": "string", "description": "colora: «giallo», «testo rosso», «grassetto», «nessuno» per toglierlo"},
                "solo_vuote": {"type": "boolean", "description": "compila: true per non toccare le caselle dove c'e' gia' scritto qualcosa"},
                "anche_doppie": {"type": "boolean", "description": "aggiungi: true se la riga c'e' gia' e l'utente la vuole due volte"},
                "spiegazione": _SPIEGA}, ["file", "che"]),
    _strumento("pc_accendi", "Accende da lontano un PC dell'utente che e' spento: i PC fissi collegati col cavo di rete "
               "(nell'elenco dei PC: «si puo' accendere da lontano»). Il segnale lo manda un altro PC acceso nella stessa "
               "casa; poi aspetta fino a 3 minuti che il PC si accenda e si colleghi, e tu continui il lavoro che l'utente "
               "aveva chiesto su quel PC. Usalo quando l'utente chiede di accendere un PC, o chiede una cosa su un PC "
               "spento che si puo' accendere. Un portatile solo Wi-Fi da spento non si accende da lontano: diglielo.",
               {"pc": {"type": "string", "description": "il nome del PC da accendere (es. PC2)"},
                "spiegazione": _SPIEGA}, []),
    _strumento("pc_accedi", "Entra in Windows su un PC dell'utente fermo alla schermata di accesso, o sblocca lo schermo "
               "bloccato: l'app mostra all'utente una casella sicura dove scrive lui il PIN o la password di Windows (tu "
               "non lo vedi: non chiederlo MAI in chat e non scriverlo mai). Serve l'«Accesso da lontano» acceso su quel PC "
               "(nell'elenco dei PC: «alla schermata di accesso»). Dopo, continua il lavoro che l'utente aveva chiesto.",
               {"pc": {"type": "string", "description": "il nome del PC (es. PC2)"}}, []),
    # «Guardami e rifallo» (app/guardami.py, app/pc_guardami.py)
    _strumento("pc_guardami", "Impara un'operazione guardando l'utente farla a mano sul PC, e poi la rifa' da solo. "
               "«Guardami/impara come faccio X»: azione inizia (Jack fa una foto a ogni clic e Invio, non registra i tasti, "
               "massimo 3 minuti), l'utente fa l'operazione e scrive «fatto»: azione fine con un nome, e la procedura a "
               "passi viene salvata. «Rifai X»: azione rifai col nome (e i dati che cambiano): ricevi i passi e li esegui "
               "con gli strumenti dello schermo. Anche elenca, elimina, e correggi (passi riscritti).",
               {"pc": _PC_SCELTA,
                "azione": {"type": "string", "enum": ["inizia", "fine", "rifai", "elenca", "elimina", "correggi"]},
                "nome": {"type": "string", "description": "nome della procedura, es. «fattura del mese»"},
                "nota": {"type": "string", "description": "per fine: cosa ha detto l'utente dell'operazione"},
                "dati": {"type": "string", "description": "per rifai: i dati che cambiano questa volta (nome, data...)"},
                "passi": {"type": "string", "description": "per correggi: i passi riscritti"}}, ["azione"]),
]
_NOMI_SISTEMA = {t["function"]["name"] for t in TOOLS_SISTEMA}

_SCRIVONO_PC = {"scrivi_file": "Crea o riscrive", "modifica_file": "Modifica", "elimina_file": "Elimina",
                "ripristina_file": "Ripristina"}
_SCRIVONO_CODICE = {"scrivi_file_progetto": "Crea o riscrive", "modifica_file_progetto": "Modifica",
                    "elimina_file_progetto": "Elimina"}
_SCHERMO_LEGGE = {"pc_guarda_schermo", "pc_leggi_schermo", "pc_finestra_leggi", "pc_elementi", "pc_finestre", "pc_foto_schermo", "pc_browser_elementi",
                  "pc_browser_leggi", "pc_browser_guarda", "pc_aspetta", "pc_browser_aspetta", "pc_mostra_dove"}   # pc_mostra_dove: i clic li fa l'utente
_COSE_SISTEMA = {"luminosita": "Luminosità", "volume": "Volume", "muto": "Audio muto", "blocca": "Blocca il PC",
                 "spegni_schermo": "Spegni lo schermo", "batteria": "Batteria", "tema": "Tema", "sfondo": "Sfondo",
                 "schermo_si_spegne": "Spegnimento dello schermo", "pc_si_sospende": "Sospensione", "avvio": "Avvio automatico",
                 "doppio_clic": "Velocità del doppio clic", "velocita_mouse": "Velocità del mouse", "grandezza_freccia": "Grandezza della freccia", "mano_mouse": "Pulsanti del mouse",
                 "estensioni_file": "Estensioni dei file", "file_nascosti": "File nascosti", "cronologia_appunti": "Cronologia degli appunti"}
# Gli schermi che Jack sta usando adesso: utente -> chat -> {pc: come dire al PC di che chat si tratta}. A fine risposta o
# con Stop il PC lo sa, e lo Stop di una chat non ferma le altre.
SCHERMI_IN_USO: dict[str, dict[str, dict[str, dict]]] = {}
# Mouse e tastiera di un PC sono uno solo: se li sta usando un'altra chat si aspetta il turno (turno_schermo.py, sul PC).
ATTESA_SCHERMO = 150       # secondi in tutto per un gesto: aspettare il turno, che l'utente lasci il mouse, farlo
_PER_IL_GESTO = 30         # di quelli, quanti restano per farlo: il PC non comincia quando qui si e' gia' smesso di aspettare
_DIRE_CHI_CE = 2           # dopo tanti secondi l'utente legge chi sta usando il mouse
# Le ultime foto mandate in una chat di Jack Code (solo in memoria, per un'ora): «disegnala» puo' arrivare
# nel messaggio dopo quello con la foto.
_FOTO_CHAT: dict[tuple[str, str], tuple[float, list[str]]] = {}
DURATA_FOTO_CHAT = 3600
