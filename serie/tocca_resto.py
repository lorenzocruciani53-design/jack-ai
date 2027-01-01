"""Gli altri rimedi, uno per difetto, nella MIA copia (corretto/)."""
import pathlib
q = pathlib.Path(__file__).parent / "corretto/app"
def cambia(nome, *coppie):
    p = q / nome; t = p.read_text(encoding="utf-8")
    for v, n in coppie:
        assert t.count(v) == 1, (nome, t.count(v), v[:90])
        t = t.replace(v, n)
    p.write_text(t, encoding="utf-8", newline="\n")

# (d) la finestra che ha aperto lui non si chiude
cambia("pc_guida.py", ("""    if any(e.get("t") in ("campo di testo", "area di testo") and e.get("v") and not e.get("d") for e in dati.get("elementi") or []):
        return ""
    return b._via_il_riquadro""", """    if any(e.get("t") in ("campo di testo", "area di testo") and e.get("v") and not e.get("d") for e in dati.get("elementi") or []) or dati.get("davanti") and dati["davanti"] == m.get("sua_finestra"):
        return ""
    return b._via_il_riquadro"""), ("""        if not leggero and _sgombra(b, m, a, dati):
""", """        if che["che"] == "fatto" and not scheda and segni["prima"].get("url") == dati.get("url") and dati.get("davanti") and dati["davanti"] != segni["prima"].get("davanti"):
            m["sua_finestra"] = dati["davanti"]   # l'ha aperta il suo clic: e' il passo dopo, non una pubblicita'
        if not leggero and _sgombra(b, m, a, dati):
"""))
cambia("guida.py", ("""una.nome in ("newsletter", "notifiche")):
        return None""", """una.nome in ("newsletter", "notifiche", "registrarsi", "scaricare")):
        return None"""),
# (e) togliere una spunta
("""        for sceglie_lui in (self._serve_un_account(vista), self._la_regione(vista)):   # ne ha presa""", """        if v.get("t") in ("casella", "interruttore") and pc_pagina.acceso(v) and _SPEGNE.search(piano(self.obiettivo)):
            scritto = "no"
        for sceglie_lui in (self._serve_un_account(vista), self._la_regione(vista)):   # ne ha presa"""),
("""def parole_utili(obiettivo: str) -> list[str] | None:""", """_SPEGNE = re.compile(r"\\b(?:togli\\w*|levar\\w*|disattiv\\w*|spegn\\w*|disabilit\\w*|deselezion\\w*|rimuov\\w*|turn off|disable|uncheck)\\b")


def parole_utili(obiettivo: str) -> list[str] | None:"""),
# (f) tante cose uguali senza la loro riga: non si sceglie la prima
("""            if len(uguali) == 1 and len({v.get("g") or "" for _n, v in trovati}) > 1:""", """            if len(uguali) == 1 and len(trovati) > 2 and not any(v.get("g") or v.get("va") for _n, v in trovati):
                return None
            if len(uguali) == 1 and len({v.get("g") or "" for _n, v in trovati}) > 1:"""))
cambia("guida_chat.py", ("""{"acceso": True} if p.fai == "spunta" else {}""", """{"acceso": pc_pagina.si_o_no(p.valore) is not False} if p.fai == "spunta" else {}"""))
cambia("pc_pagina.py", ("""      if (uguali.length > 1 && uguali.length <= 80 && !(el.href && uguali.every((u) => u.el.href === el.href))) {
        let scheda = null;
        for (let x = su(el), i = 0; x && i < 12; x = su(x), i++) { if (uguali.some((u) => u !== e && x.contains(u.el))) break; scheda = x; }
""", """      if (uguali.length > 1 && !(el.href && uguali.every((u) => u.el.href === el.href))) {
        if (!uguali.quanti) { uguali.quanti = new Map(); for (const u of uguali) for (let x = su(u.el), i = 0; x && i < 12; x = su(x), i++) uguali.quanti.set(x, (uguali.quanti.get(x) || 0) + 1); }
        let scheda = null;
        for (let x = su(el), i = 0; x && i < 12; x = su(x), i++) { if (uguali.quanti.get(x) > 1) break; scheda = x; }
"""))
# (f2) lontane: due righe diverse non sono la stessa cosa; (g) niente segreti nelle novita'
cambia("pc_guida.py", ("""{(e.get("t"), _liscio(e.get("n")), e.get("va") or "") for e in scelti}, []""", """{(e.get("t"), _liscio(e.get("n")), e.get("va") or "", e.get("g") or "") for e in scelti}, []"""),
("""        chi = (e.get("t"), _liscio(e.get("n")), e.get("va") or "")
""", """        chi = (e.get("t"), _liscio(e.get("n")), e.get("va") or "", e.get("g") or "")
"""),
("""    cambi = [c for c in [*note, *d["cambi"]] if " ora contiene «" not in c][:6]""", """    cambi = [_senza_chiavi(c.replace(str(dati.get("url") or "\\0")[:100], _indirizzo(dati.get("url"))[:100])) for c in [*note, *d["cambi"]] if " ora contiene «" not in c][:6]"""),
("""    cambi = [*(f"si legge in piu': «{testo[:160]}»" for""", """    cambi = [*(f"si legge in piu': «{_senza_chiavi(testo)[:160]}»" for"""),
(""""davanti": dati.get("davanti") or "", "avvisi": dati.get("avvisi") or [], "verifica\"""", """"davanti": _senza_chiavi(str(dati.get("davanti") or "")), "avvisi": [_senza_chiavi(str(x)) for x in dati.get("avvisi") or []], "verifica\""""),
# (h) una domanda scritta mentre c'e' una finestrella OK/Annulla
("""        fine, passo = time.time() + 40, m.get("guida")
""", """        passo = m.get("guida")
        fine = time.time() + (3 if passo else 40)
"""),
("""        letta = _con_pazienza(b, m, lambda: pagina(b, m, a.get("parole_utili") or (), col_testo=bool(a.get("col_testo")), voci_utili=a.get("voci_utili")), fine)
""", """        try:
            letta = _con_pazienza(b, m, lambda: pagina(b, m, a.get("parole_utili") or (), col_testo=bool(a.get("col_testo")), voci_utili=a.get("voci_utili")), fine)
        except _Scaduta:
            if not passo:
                raise
            letta = {"testo": f"Il sito ha aperto una finestrella con OK e Annulla: «{((b._STATO['cdp'].pagina(m['sessione'])['domanda'] or {}).get('testo') or '')}»"}
"""),
# (i) il tasto destro, o premere e andarsene, non e' averlo fatto
("""if (mio && t === "pointerdown" && !["scrivi", "guarda", "passa"].includes(fai)) premuto();""", """if (mio && t === "pointerdown" && e.button === (fai === "destro" ? 2 : 0) && !["scrivi", "guarda", "passa"].includes(fai)) premuto();"""),
("""                altrove, da_quando = str(x.get("n") or x.get("t") or ""), time.time()
""", """                altrove, da_quando, qui["premuto"] = str(x.get("n") or x.get("t") or ""), time.time(), 0.0
"""),
# (j) finestra bassa
("""tutti.dentro = { x: ix(cx - nw / 2), y:""", """tutti.dentro = { x: cx > W / 2 ? BORDO : Math.max(BORDO, W - nw - BORDO), y:"""),
# (k) la pagina non balla
("""    p.segno.style.setProperty("--jack-ox", (a.w + 34) / (a.w + 6)); p.segno.style.setProperty("--jack-oy", (a.h + 34) / (a.h + 6));
""", """    const [ex, ey] = quanto_c_e(a, 14); p.segno.lastChild.style.right = -Math.min(11, ex + 3) + "px";
    p.segno.style.setProperty("--jack-ox", (a.w + 6 + 2 * ex) / (a.w + 6)); p.segno.style.setProperty("--jack-oy", (a.h + 6 + 2 * ey) / (a.h + 6));
"""),
("""  const posa = (a) => {
""", """  const quanto_c_e = (a, quanto) => [LARGO() - a.x - a.w, innerHeight - a.y - a.h].map((x) => Math.max(0, Math.min(quanto, x - 4)));   // fuori dalla pagina farebbe nascere le barre di scorrimento
  const posa = (a) => {
"""),
("""    if (!calmo) p.segno.animate([{ opacity: 0, scale: `${(a.w + 56) / a.w} ${(a.h + 56) / a.h}` }""", """    const [ax, ay] = quanto_c_e(a, 28);
    if (!calmo) p.segno.animate([{ opacity: 0, scale: `${(a.w + 2 * ax) / a.w} ${(a.h + 2 * ay) / a.h}` }"""),
# (l) i siti che riscrivono la parte dopo «#» mentre si scorre
("""    if (location.href !== g.url) { g.url = location.href; dice({ che: "indirizzo" }); }
""", """    if (location.href !== g.url) {
      const solo = location.href.split("#")[0] === g.url.split("#")[0] && !/^#!?\\//.test(location.hash) && !/#!?\\//.test(g.url) && !g.premuto;
      g.url = location.href; if (!solo) dice({ che: "indirizzo" });
    }
"""),
("""    J.sorveglia(); dice({ che: "premuto" });
""", """    J.sorveglia(); dice({ che: "premuto" }); g.premuto = true;
"""),
# (m) html{zoom}
("""    if (ospite.parentNode !== dove) dove.append(ospite);
""", """    if (ospite.parentNode !== dove) dove.append(ospite);
    const z = dove.currentCSSZoom || 1; if (z !== zoom) { zoom = z; ospite.style.setProperty("zoom", String(1 / z), "important"); }
"""),
("""  let non_sente = false;
""", """  let non_sente = false, zoom = 1;
"""),
# (n) dentro un riquadro: coperto, e la fine
("""    if (g.fisso) return;
    if (!g.els.some(visto) || !e_lui()) {""", """    if (g.fisso) {
      const r = dove(), x = r && r.x + r.w / 2, y = r && r.y + r.h / 2;
      if (!r || !inVista(r) || g.o.fai === "tu" || J.arriva(g.quadro, x, y)) { g.coperta = 0; return; }
      g.coperta = g.coperta || ora;
      const c = ora - g.coperta > 700 && !g.detta && J.coperchio(x, y);
      if (c) { g.detta = true; dice({ che: "coperto", quali: J.dentroDi(c), da: String(c.getAttribute("aria-label") || c.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 80) }); }
      return;
    }
    if (!g.els.some(visto) || !e_lui()) {"""),
("""    m["guida"] = None
    if che == "fine":   # da qui""", """    qui, m["guida"] = m.get("guida"), None
    if qui and qui.get("quadro"):
        _pulisci(b, m, qui)
    if che == "fine":   # da qui"""))
# (o) la finestra dove sta lavorando l'utente non si sposta
cambia("pc_browser.py", ("""(m for m in _MANI.values() if not m.get("dove") and _viva(m) and (m["chat"] == chat""", """(m for m in _MANI.values() if not m.get("dove") and not m.get("guidata") and not m.get("dell_utente") and _viva(m) and (m["chat"] == chat"""))
print("fatto")
