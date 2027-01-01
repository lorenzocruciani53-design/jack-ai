"""Rimedio (a): la riga si controlla anche al primo disegno, e anche per caselle e campi."""
import pathlib
p = pathlib.Path(__file__).parent / "corretto/app/pc_guida.py"
t = p.read_text(encoding="utf-8")
v1 = "    if (chiesti.length === 1 && !o.fisso && !els.length) els.push(...[lo_stesso(o)].filter(Boolean));\n"
n1 = """    if (chiesti.length === 1 && !o.fisso && (!els.length || o.g && !la_scheda(o, els[0]))) {
      const suo = lo_stesso(o); let quasi = false;
      for (let x = els[0] && su_di(els[0]), i = 0; !suo && x && i < 12; x = su_di(x), i++) quasi = quasi || x.nodeType === 1 && senza_numeri(J.diChi(x, o.n)) === senza_numeri(o.g);
      if (suo) els[0] = suo; else if (!quasi) els.length = 0;
    }
"""
v2 = """    if (!o.n || g.els.length > 1 || !["clicca", "doppio", "destro"].includes(o.fai)) return true;
    if (g.scheda && (!g.scheda.contains(el) || J.diChi(g.scheda, o.n) !== o.g)) return false;
"""
n2 = """    if (!o.n || g.els.length > 1) return true;
    if (g.scheda && (!g.scheda.contains(el) || J.diChi(g.scheda, o.n) !== o.g)) return false;
    if (!["clicca", "doppio", "destro"].includes(o.fai)) return true;
"""
assert t.count(v1) == 1 and t.count(v2) == 1
p.write_text(t.replace(v1, n1).replace(v2, n2), encoding="utf-8", newline="\n")
print("fatto")
