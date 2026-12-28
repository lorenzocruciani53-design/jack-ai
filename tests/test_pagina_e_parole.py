"""Quello che arriva all'utente e quello che Jack legge in una pagina lunga: le parole dell'app che non sono per lui, i prezzi in fondo, le parole cercate in un altro modo (28/12/2026). Senza AI."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import formato, pc_pagina as P, strumento_giusto, testo_interno as T, vuole_fare  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


# ---- le note dell'app, ricopiate in testa alla risposta
NOTA = "(Controllo automatico di Jack, non dell'utente) Hai guardato una pagina sola. L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato. Il prezzo cercalo ancora."
MESSAGGI = [{"role": "user", "content": "quanto costa Spotify?"}, {"role": "assistant", "content": "Non lo trovo."}, {"role": "user", "content": NOTA}]
pulita = T.senza_note_copiate(MESSAGGI, "L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi già trovato.\n\nSpotify Individual costa 11,99 € al mese.")
ver(pulita == "Spotify Individual costa 11,99 € al mese." or "utente vede" not in pulita, "la nota ricopiata sparisce", pulita)
resta = "L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato."
ver(T.senza_note_copiate(MESSAGGI[:1], resta + " Così dice il manuale.") == resta + " Così dice il manuale.", "se non e' una nota di adesso resta", T.senza_note_copiate(MESSAGGI[:1], resta))
ver(T.senza_note_copiate(MESSAGGI, "Lo strumento migliore è il cacciavite.") == "Lo strumento migliore è il cacciavite.", "una frase dell'AI non si tocca")
# ---- le scuse a un controllo che l'utente non ha visto
for frase in ("Il controllo ha ragione su un punto: il prezzo non c'era.", "Ho verificato e corretto tutto.", "Ho scritto una cifra che non avevo letto: la elimino.", "Hai ragione, mi scuso."):
    visto = T.senza_scuse(f"{frase}\n\nIl biglietto costa 18 €.")
    ver(visto.strip() == "Il biglietto costa 18 €.", f"via «{frase}»", visto)
for frase in ("Ho verificato gli orari: il museo apre alle 9.", "Il controllo costa 30 euro.", "Ho corretto il testo: eccolo."):
    ver(T.senza_scuse(f"{frase}\n\nAltro.").startswith(frase[:12]), f"«{frase}» resta", T.senza_scuse(f"{frase}\n\nAltro."))
# ---- «la domanda», ricopiata dall'esempio
detta = formato.scelta_dal_codice("Ecco.\n\n```scelta\nLa domanda\n- Sì, prenota\n- No, basta così\n```") if hasattr(formato, "scelta_dal_codice") else ""
ver("La domanda" not in detta and "- Sì, prenota" in detta, "«La domanda» non e' una domanda", detta)
# ---- «guidami a trovare» e' «trovami»
for detto, visto in (("guidami a trovare un volo da Bologna a Parigi", "trovami un volo da Bologna a Parigi"), ("guidami su Booking a trovare un hotel a Napoli", "trovami un hotel a Napoli"), ("aiutami a cercare una bici", "trovami una bici"), ("guidami a cambiare la password", "guidami a cambiare la password")):
    ver(vuole_fare.senza_guidami(detto) == visto, f"«{detto}»", vuole_fare.senza_guidami(detto))
ver(vuole_fare.senza_guidami(None) is None, "senza un testo niente")
# ---- «scrivi» con la parola da cercare
DATI = {"mano": {"type": "integer"}, "cerca": {"type": "string"}, "testo": {"type": "string"}, "nome": {"type": "string"}, "numero": {"type": "integer"}}
NOMI = {n: {"type": "function", "function": {"name": n, "parameters": {"type": "object", "properties": DATI}}} for n in ("pc_browser_scrivi", "pc_browser_leggi")}
visto = strumento_giusto.correggi("pc_browser_scrivi", {"mano": 1, "cerca": "prezzo"}, list(NOMI.values()))
ver(visto and visto[0] == "pc_browser_leggi" and visto[1].get("cerca") == "prezzo", "voleva trovare una parola nella pagina", visto)

# ---- una pagina lunga
RIGHE = [f"Riga di presentazione numero {i} con parole qualsiasi" for i in range(160)]
PAGINA = "\n".join([*RIGHE[:90], "Individual", "11,99 € al mese", "1 account Premium", *RIGHE[90:], "Orari", "Lunedì 14:30 - 20:00", "Martedì 10:00 - 20:00", "Mercoledì 10:00 - 20:00"])
visto = P.pezzo(PAGINA, "Mano 1", "prezzo")
ver("11,99 €" in visto and "Individual" in visto and "numero 5 " not in visto, "chi cerca «prezzo» vede la cifra, anche dove la parola non c'e'", visto[:500])
visto = P.pezzo(PAGINA, "Mano 1", "orario")
ver("Martedì 10:00 - 20:00" in visto and "Mercoledì 10:00" in visto, "«orario» trova «Orari», con tutte le righe sotto", visto[-300:])
visto = P.pezzo(PAGINA, "Mano 1", "pagamento o individual")
ver("11,99 €" in visto, "due cose in una volta: si cercano una per una", visto[:300])
ver("non c'è scritto" in P.pezzo(PAGINA, "Mano 1", "xilofono"), "quello che non c'e' lo dice")
corta = P.pezzo("Verdolini\nVia Verde 3\nTelefono 051 000000\nAperto fino alle 20", "Mano 1", "telefono")
ver("Via Verde 3" in corta and "Aperto fino alle 20" in corta, "una pagina corta si legge tutta", corta)
ver(P.altre_parole("data o biglietti") and "biglietti" in P.altre_parole("data o biglietti") and "orari" in P.altre_parole("orario"), "che altro provare", (P.altre_parole("data o biglietti"), P.altre_parole("orario")))
ver("parte 1 di 2" in P.pezzo("a" * 13_000, "t") and "la 9 non c'è" in P.pezzo("corta", "t", parte=9), "a parti", P.pezzo("corta", "t", parte=9))

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
