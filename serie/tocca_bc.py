"""Rimedi (b) e (c): richieste ancora in volo dopo il clic, e finestrelle OK/Annulla ricordate."""
import pathlib
q = pathlib.Path(__file__).parent / "corretto/app"
def cambia(nome, *coppie):
    p = q / nome; t = p.read_text(encoding="utf-8")
    for v, n in coppie:
        assert t.count(v) == 1, (nome, t.count(v), v[:80])
        t = t.replace(v, n)
    p.write_text(t, encoding="utf-8", newline="\n")
cambia("pc_browser.py", ("""        elif metodo == "Page.javascriptDialogClosed":
            self.pagina(sessione)["domanda"] = None
""", """        elif metodo == "Page.javascriptDialogClosed":
            pag = self.pagina(sessione)
            if d := pag["domanda"]:
                pag["risposte"] = [*(pag.get("risposte") or [])[-5:], (time.monotonic(), d["tipo"], d["testo"], bool(p.get("result")))]
            pag["domanda"] = None
"""))
cambia("pc_guida.py", ("""    niente = not (altra or cambi or avanti or nuovi)
""", """    dal_clic = qui["premuto"] or dal
    risposte = [x for x in segni["pag"].get("risposte") or [] if x[0] >= dal_clic]
    if che["che"] == "fatto" and any(tipo == "confirm" and not si for _q, tipo, _t, si in risposte):   # «Annulla»: ci ha ripensato
        return {"ok": True, "esito": "chiudi"}
    cambi = [*(f"si legge in piu': «{testo[:160]}»" for _q, tipo, testo, _s in risposte if tipo == "alert" and testo), *cambi][:6]
    niente = not (altra or cambi or avanti or nuovi)
"""), ("""    m["sospeso"] = None
    if (vuoto or non_si_sa and niente) and time.monotonic() - dal < A_VUOTO and not cornice.fermato():""", """    m["sospeso"] = None
    in_volo = vuoto and any(v[0] >= dal_clic - .05 for v in list(segni["pag"]["in_volo"].values()))   # il suo clic ha mandato qualcosa, e il sito non ha ancora risposto
    if in_volo and time.monotonic() - dal < 15 and not cornice.fermato():
        time.sleep(0.3)
        return _com_e_adesso(b, m, a, qui, che)
    if in_volo:   # mai «Riprova» su una cosa che e' partita
        vuoto, cambi = False, ["il sito sta ancora lavorando"]
    if (vuoto or non_si_sa and niente) and time.monotonic() - dal < A_VUOTO and not cornice.fermato():"""))
print("fatto")
