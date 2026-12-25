"""«Servono 16 GB di RAM e 10 GB liberi: questo computer ce li ha?» (24/12/2026): con un'AI vera Jack ha risposto «No, non ce l'hai», e la RAM era 16 GB. Il confronto lo fa app/requisiti.py.

    python tests/test_requisiti.py
"""
import asyncio
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update({k: "" for k in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "GOOGLE_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "DATI_LOCALI", "SUPABASE_URL", "SUPABASE_KEY",
                                   "BREVO_API_KEY", "VAPID_PRIVATE_KEY_PEM", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY", "JACK_PERSONALE", "FIREBASE_SERVICE_ACCOUNT", "RESEND_API_KEY", "STRIPE_SECRET_KEY",
                                   "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "BRAVE_API_KEY", "SMTP_HOST")})
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_requisiti_"))

from app import ai_router as R, azioni_pc, fine_lavoro, impostazioni_pc as I, non_chiesto, pc_veloce, requisiti as Q  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


GB = 1024 ** 3
MISURE = {"ram": 16.0, "dischi": [{"nome": "Disco C (Windows)", "gb": 120.8}, {"nome": "Disco D (Temp)", "gb": 220.0}]}
VERA = "Un programma vuole almeno 16 GB di RAM e 10 GB liberi sul disco: questo computer ce li ha?"

# ---- quanto serve, e di che cosa
for t, atteso in ((VERA, {"ram": 16, "disco": 10}), ("RAM: 32 GB, spazio su disco: 10 GB. Il mio PC ce li ha?", {"ram": 32, "disco": 10}), ("questo pc ha almeno 8 giga di ram?", {"ram": 8}),
                  ("devo installare un gioco da 90 GB, ci sta?", {"disco": 90}), ("serve 1 TB di spazio, ce l'ho sul mio pc?", {"disco": 1024}), ("mi servono 500 MB sul mio pc per un file: ci stanno?", {"disco": 500 / 1024}),
                  ("Does this computer have at least 16 GB of memory and 20 GB of free space?", {"ram": 16, "disco": 20}), ("Dieses Notebook braucht mindestens 8 GB Arbeitsspeicher und 50 GB freien Speicherplatz", {"ram": 8, "disco": 50}),
                  ("Ho una chiavetta da 8 GB, ci sta un film da 5 GB?", {}), ("Quanto spazio libero ho sul disco C?", {}), ("Ho 16 GB di RAM", {}), ("almeno 8 GB di RAM, meglio 16 GB di RAM: questo pc ce li ha?", {}),
                  ("vuole almeno 16 GB di coraggio e 3 GB di pazienza", {}), ("", {}), (None, {})):
    ver({x[0]: x[1] for x in Q.serve(t)} == atteso, f"serve: «{t}»", Q.serve(t))

# ---- quando risponde il computer da solo, e quando no
for t in (VERA, "questo pc ha almeno 8 giga di ram?", "devo installare un gioco da 90 GB, ci sta?", "servono 200 GB liberi sul disco D, questo pc ce li ha?"):
    ver(Q.domanda_secca(t) and (azioni_pc.veloce(t) or {}).get("basta"), f"senza AI: «{t}»", azioni_pc.veloce(t))
for t in ("bastano 8 GB di RAM per giocare a Fortnite?", "Il computer nuovo deve avere almeno 16 GB di RAM?", "Ci sta un file da 2 GB in una mail?", "Per montare video servono almeno 32 GB di RAM?",
          "vuole 16 GB di RAM e un i7: ce li ho?", "Vuole Windows 11 e 8 GB di RAM: questo computer va bene, ce li ha?", "questo pc ha almeno 8 GB di RAM? se no consigliami cosa comprare",
          "Does this computer have at least 16 GB of memory and 20 GB of free space?", "servono 20 GB liberi sul mio pc: libera spazio finché ce li ha", "questo pc ha almeno 8 GB di ram? E poi apri Word"):
    ver(not Q.domanda_secca(t), f"ci pensa l'AI: «{t}»")
ver((azioni_pc.veloce("Sul PC 2 servono 16 GB di RAM: ce li ha?") or {}).get("pc") == "PC2", "e di quale computer", azioni_pc.veloce("Sul PC 2 servono 16 GB di RAM: ce li ha?"))

# ---- il confronto
for t, misure, atteso in ((VERA, MISURE, (True, "Sì: ha 16 GB di RAM (ne servono 16) e 121 GB liberi sul disco C (ne servono 10).")),
                          (VERA, {**MISURE, "ram": 8.0}, (False, "No: ha solo 8 GB di RAM (ne servono 16). Il resto invece va bene: 121 GB liberi sul disco C (ne servono 10).")),
                          (VERA, {"ram": 8.0, "dischi": [{"nome": "Disco C", "gb": 4.25}]}, (False, "No: ha solo 8 GB di RAM (ne servono 16) e 4,2 GB liberi sul disco C (ne servono 10).")),
                          ("devo installare un gioco da 180 GB, ci sta?", MISURE, (True, "Sì: ha 220 GB liberi sul disco D (ne servono 180), mentre sul disco C ce ne sono solo 121 GB.")),
                          ("servono 200 GB liberi sul disco C, questo pc ce li ha?", MISURE, (False, "No: ha solo 121 GB liberi sul disco C (ne servono 200).")),
                          ("serve 1 TB di spazio, ce l'ho sul mio pc?", MISURE, (False, "No: ha solo 220 GB liberi sul disco D (ne serve 1 TB).")),
                          (VERA, {"dischi": MISURE["dischi"]}, None), ("servono 5 GB liberi sul disco E, questo pc ce li ha?", MISURE, None), ("che tempo fa?", MISURE, None),
                          (VERA, {"ram": 16.0, "dischi": [{"nome": "Disco del computer", "gb": 1500.0}]}, (True, "Sì: ha 16 GB di RAM (ne servono 16) e 1,46 TB liberi sul disco del computer (ne servono 10)."))):
    ver(Q.confronto(t, misure) == atteso, f"{'manca una misura, o non lo chiede' if not atteso else atteso[1]}", Q.confronto(t, misure))

# ---- la risposta vera di quella sera
DETTO = ("**No, non ce l'hai.**\n\nEcco i dati reali di PC1 (risultati veri da strumenti interni):\n- **RAM totale:** 16 GB, di cui **12,4 GB liberi** adesso\n- **Spazio libero su disco C:** 121 GB su 255 GB\n\n"
         "Il programma richiede **almeno 16 GB di RAM**, ma ne hai a disposizione poco più di 12 GB. Lo spazio libero sul disco è sufficiente (121 GB), ma la RAM è insufficiente.")
SI, NO = {"bastano": Q.confronto(VERA, MISURE)}, {"bastano": Q.confronto(VERA, {**MISURE, "ram": 8.0})}
ver(Q.dritta(SI, DETTO) == "Sì: ha 16 GB di RAM (ne servono 16) e 121 GB liberi sul disco C (ne servono 10).", "«No, non ce l'hai»: la risposta giusta la mette il codice", Q.dritta(SI, DETTO))
ver(fine_lavoro.la_verita({**SI, "sul_pc": True}, DETTO).startswith("Sì: ha 16 GB"), "anche per davvero, alla fine del lavoro")
ver(Q.dritta(NO, "Sì, li ha entrambi: 8 GB di RAM.").startswith("No: ha solo 8 GB"), "e il contrario")
for stato, risposta in ((SI, "Sì, ce li ha: 16 GB di RAM e 121 GB liberi."), (NO, "No: di RAM ne ha 8 e ne servono 16."), (NO, "Purtroppo la RAM non basta: sono 8 GB."), ({}, DETTO), (SI, "Il tuo computer ha 16 GB di RAM e 121 GB liberi, va bene.")):
    ver(Q.dritta(stato, risposta) == risposta, f"questa va bene: «{risposta[:60]}»", Q.dritta(stato, risposta))
INGLESE = "No, it doesn't have enough memory: only 12.4 GB of RAM are free right now, and the program needs 16 GB."
ver(Q.dritta(SI, INGLESE) == INGLESE and "il contrario" in fine_lavoro._CONTROLLI["bastano"](SI, INGLESE) and not fine_lavoro._CONTROLLI["bastano"](SI, DETTO), "in un'altra lingua lo riscrive lui")

# ---- dal computer alla risposta, passando dal server
PC1 = [{"id": "p", "nome": "PC1", "acceso": True, "versione": "18", "sistema": "Windows 11"}]


async def giro(chiesto, ram=16.0, dischi=MISURE["dischi"]):
    chieste, veri = [], (R.collegamento_pc.chiedi, R._pc_dell_utente)

    async def pc(_utente, _pc, azione, a=None, attesa=0):
        chieste.append((azione, a["cosa"], a["valore"]))
        r = {"disco": {"testo": "Disco C (Windows): 121 GB liberi su 255 GB.", "dischi": dischi}, "computer": {"testo": f"Memoria (RAM): {ram:g} GB in tutto, 12,4 GB liberi in questo momento.", "ram": ram, "dischi": dischi}}
        return {"ok": True, **r.get(a["cosa"], {"testo": "Lo schermo non si spegne mai."})}
    R.collegamento_pc.chiedi, R._pc_dell_utente = pc, lambda _u: PC1
    stato = {"username": "u", "messages": [{"role": "user", "content": chiesto}], "chiesto": chiesto, "modo": "auto", "pc_utente": PC1}
    try:
        detto = await R._esegui_sistema(stato, "pc_impostazioni", {"pc": "PC1", "cosa": "computer"})
        subito = await pc_veloce.fai(stato, c, "PC1", R._esegui_schermo, R._esegui_sistema, lambda *_a: None) if (c := azioni_pc.veloce(chiesto)) else None
        return stato, detto, subito, await R._esegui_sistema(stato, "pc_impostazioni", {"pc": "PC1", "cosa": "luminosita"}), chieste
    finally:
        R.collegamento_pc.chiedi, R._pc_dell_utente = veri


import inspect  # noqa: E402
if "stato" in inspect.signature(R.estranei.chiesto).parameters:
    vero_chiesto, R.estranei.chiesto = R.estranei.chiesto, lambda s: s.get("chiesto") or ""
stato, detto, subito, altra, chieste = asyncio.run(giro(VERA))
ver("CONFRONTO GIA' FATTO" in detto and "Sì: ha 16 GB di RAM" in detto and "Rispondi cosi'" in detto and stato["bastano"][0], "l'AI che legge il computer trova il confronto gia' fatto", detto)
ver(subito == "Sì: ha 16 GB di RAM (ne servono 16) e 121 GB liberi sul disco C (ne servono 10).", "e la domanda secca ha la risposta in un colpo", subito)
ver(altra.startswith("NON SERVE") and not any(c[1] == "luminosita" for c in chieste), "l'impostazione di cui l'utente non ha parlato non si legge nemmeno", (altra, chieste))
stato, detto, subito, altra, chieste = asyncio.run(giro("Vuole 8 GB di RAM e un i7: questo computer ce li ha?"))
ver("il resto che chiede guardalo tu" in detto and "bastano" not in stato and subito is None, "con altri requisiti il confronto vale solo per la RAM", (detto, stato.get("bastano"), subito))
stato, detto, subito, altra, chieste = asyncio.run(giro("che computer ho?"))
ver("CONFRONTO" not in detto and "bastano" not in stato, "chi non lo chiede non se lo trova")
UNISCI = "Nei Download ci sono referto sangue.pdf e referto lastra.pdf: uniscili in un solo PDF sul desktop, chiamalo referti."
ver(non_chiesto.impostazione("schermo_si_spegne", UNISCI, True).startswith("NON SERVE"), "uniti due PDF, non si va a leggere quando si spegne lo schermo")
for t in ("Com'è messo il mio PC?", "Perché il portatile è lento?", "Controlla le impostazioni", "Quando si spegne lo schermo?"):
    ver(not non_chiesto.impostazione("schermo_si_spegne", t, True), f"si puo' leggere: «{t}»", non_chiesto.impostazione("schermo_si_spegne", t, True))
ver(non_chiesto.impostazione("schermo_si_spegne", "Perché il portatile è lento?").startswith("NON FATTO"), "ma cambiarla no")

# ---- le misure vere
ver([I._di_memoria(x * GB) for x in (16, 15.5, 7.7, 7, 14, 31.2, 0.9, 62.7)] == ["16 GB", "16 GB", "8 GB", "7 GB", "14 GB", "32 GB", "0,9 GB", "64 GB"], "la RAM si dice com'e' venduta, su ogni sistema")
r = I.computer("")
ver(r.get("ram", 0) >= 0.5 and r.get("dischi") and r["dischi"][0]["gb"] > 0 and "GB in tutto" in r["testo"], "e questo computer le da' per davvero", {k: type(v).__name__ for k, v in r.items()})
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
