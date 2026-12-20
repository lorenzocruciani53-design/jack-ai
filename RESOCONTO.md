> **Attenzione: questo resoconto è fermo al 5/12/2026 e non segue più il codice.** Per come funziona Jack oggi
> guarda `MOTORI_AI.md` e la cartella `docs/`.

# Resoconto dei lavori (5 dicembre 2026)

## Fatto e provato
- **Risposta in streaming**: il testo appare mentre Jack scrive, si vede lo stato degli strumenti («Cerco sul web…»), il pulsante di invio diventa **Stop** e la parte già scritta resta salvata. Provato con un finto OpenRouter che manda flussi SSE (strumenti a pezzi, errori a metà, Stop, 429).
- **Ripiego automatico di modello**: se il modello principale è sovraccarico (429 al minuto o errore del server) Jack prova da solo Gemma 4 31B e Nemotron Lightning (gratuiti, scelti dall'elenco attuale di OpenRouter). Non ripiega sul limite *giornaliero* (è condiviso).
- **Jack sul telefono** (Wi-Fi di casa): interruttore in Impostazioni → Computer e app, indirizzo + codice QR, installabile come app. `telefono_internet.bat` per un indirizzo https temporaneo (tunnel Cloudflare gratuito).
- **Sicurezza**: blocco dopo 5 password sbagliate (15 min) non aggirabile con intestazioni inventate; il controllo del PC funziona solo se la richiesta arriva da 127.0.0.1/localhost *e* senza intestazioni di proxy (neanche un tunnel lo sblocca); cookie `Secure` su https; intestazioni di sicurezza.
- **Nuovi strumenti di Jack**: calcolatrice esatta (senza `eval`, provata con tentativi di abuso), data/ora nei fusi orari, meteo.
- **Chat**: suggerimenti nella chat vuota, pulsante Copia sulle risposte, incolla/trascina file, Esporta chat in Markdown, Istruzioni personali (Impostazioni → Funzioni).
- **Aggiornamenti automatici**: `.env` letto anche con BOM/UTF-16, errori di GitHub spiegati, `controlla_aggiornamenti.bat` per la diagnosi (vedi sotto).
- Tutti i test precedenti (fasi A/B/C, aggiornamenti, interfaccia) rifatti: passano. I test sono in `tests/` (vedi `tests/LEGGIMI.md`).

## Non provato (serve il tuo PC / internet vero)
- Tutto su **Windows reale**: installazione, finestra nativa, controllo del PC, firewall alla prima apertura sulla rete, `telefono_internet.bat` (download di cloudflared).
- **Meteo**: il servizio Open-Meteo non è raggiungibile da dove sviluppo; il codice è provato con risposte simulate nel formato documentato.
- Il vero **OpenRouter** (qui sempre simulato: streaming e ripiego sono provati sul protocollo, non sui modelli veri).

## Da fare tu
1. **Aggiornamento**: l'aggiornatore ha dato 401 sul tuo PC. Scarica lo ZIP di `main` (commit più recente) e sovrascrivi i file, poi doppio clic su `controlla_aggiornamenti.bat`: dice quale passo fallisce (token, permessi, rete). Alternativa: rendere pubblico il repository (nessun token).
2. **Cambia le chiavi** incollate in chat in passato (token GitHub, OpenRouter, Supabase service_role) e mettile solo in `.env`.
3. Dopo l'aggiornamento: Impostazioni → *Computer e app* → *Usa Jack dal telefono*, chiudi e riapri Jack, inquadra il QR.

## Idee non fatte (per una prossima volta)
Comando del PC da telefono (volutamente NO: è la parte più rischiosa), voce migliore, canvas/artefatti, ramificazione delle chat, promemoria con notifiche.
