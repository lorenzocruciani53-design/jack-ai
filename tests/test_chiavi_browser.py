"""Le chiavi copiate da un sito (app/pc_browser.py): Jack non le legge mai, nemmeno tagliate, e niente si blocca con testi strani."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import insieme, pc_browser as b, pc_pagina  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


FINTA = "zz9" + "Qw7e" * 8
b._COPIATI["A"] = {"testo": FINTA, "da": "a.it", "quando": time.time()}
r = b._senza_copiati(f"prima {FINTA} e tagliata {FINTA[:14]}… fine")
ver("zz9" not in r and r.count("(la chiave copiata)") == 2 and r.endswith("… fine"), "intera o tagliata, non si vede", r)
b._COPIATI["A"] = {"testo": "la chiave copiata", "da": "a.it", "quando": time.time()}
ver(b._senza_copiati("x la chiave copiata y") == "x (la chiave copiata) y", "un testo uguale al segnaposto non gira all'infinito")
b._COPIATI["A"]["quando"] -= b._COPIA_VALE + 1
b._senza_copiati("x")
ver("A" not in b._COPIATI, "dopo un po' si dimentica")
nota = "sk" + "-prova-" + "a1B2" * 8
ver(nota not in b._senza_copiati(f"Chiave: {nota}"), "una chiave che si riconosce non si legge nemmeno prima di copiarla")
ver(b._senza_copiati("https://a.it/pk-guida-completa-2025-per-iniziare") == "https://a.it/pk-guida-completa-2025-per-iniziare", "un indirizzo resta intero")
# Una chiave di forma mai vista, scritta per intero dove si parla di chiavi: l'AI l'ha letta, riscritta e messa nella risposta (31/12/2026). Un codice lungo da un'altra parte e' un ordine, un pacco, un file.
import re  # noqa: E402
MAI_VISTA = "vrd_" + "8fK2mQ9xT4b" * 3
for dove in (f"Mano 1: «Chiavi API» (https://a.it/chiavi)\nLa tua nuova chiave\n{MAI_VISTA}\nCopiala adesso", f"API key: {MAI_VISTA}", f"Il tuo token di accesso è {MAI_VISTA}.", f"12. campo di testo: Chiave API (contiene «{MAI_VISTA}»)", f"Your new secret key\n\n{MAI_VISTA}\n\nDone"):
    ver(MAI_VISTA not in b._senza_copiati(dove) and "(una chiave" in b._senza_copiati(dove) and pc_pagina.chiavi_in(dove) == [MAI_VISTA], f"la chiave non si legge: «{dove[:40]}»", b._senza_copiati(dove))
for dove in (f"Il tuo ordine {MAI_VISTA} è partito", "Spedizione 1Z999AA10123456784: consegna domani", "Le chiavi API si creano da Impostazioni: vedi come-creare-una-chiave-api-nel-pannello", "API keys\nhttps://a.it/api-keys/a8f5f167f44f4964e6c998dee827110c/modifica",
             "Token di accesso scaduto il 2026-12-31. Scrivi a assistenza-clienti-verdolini-2026@verdolini.it", "La tua nuova chiave: IBAN IT60X0542811101000000123456", "Chiave API: OPENROUTER_API_KEY_DEL_SERVER", "", None, 3):
    ver(pc_pagina.senza_chiavi(dove) == dove and pc_pagina.chiavi_in(dove) == [], f"e questo si legge: «{str(dove)[:60]}»", pc_pagina.chiavi_in(dove))
ver(pc_pagina.e_un_codice(MAI_VISTA) and not pc_pagina.e_un_codice("come-cambiare-la-password-2024"), "le parole non sono un codice")
for nome, si in (("Copia chiave", True), ("Copy", True), ("Kopieren", True), ("コピー", True), ("Invia", False), ("Elimina", False)):
    ver(bool(b._COPIA_NOME.search(nome)) == si, f"«{nome}»: {'si copia' if si else 'non e un pulsante Copia'}")
m = {"vista": {"url": "https://a.it/x"}}
try:
    insieme.ADESSO.set(insieme.Chi(chat="B"))
    b._incolla(m, {"confermato": True, "destinazione": "a.it"})
    ver(False, "un'altra chat non ha niente da incollare")
except b.ErroreBrowser as exc:
    ver("niente di copiato" in str(exc), "un'altra chat non ha niente da incollare", exc)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
