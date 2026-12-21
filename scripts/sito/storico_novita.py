"""Tutte le novita' mai apparse in static/novita.js, con la data in cui sono comparse (dalla storia di git)."""
import json, re, subprocess, sys
R = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
PASSO = re.compile(r'\{\s*id:\s*"([^"]+)"(.*?)\n    \}?\s*,?\s*(?=\{\s*id:|\];)', re.S)
def campo(nome, t):
    m = re.search(nome + r':\s*"((?:[^"\\]|\\.)*)"', t) or re.search(nome + r':\s*`([^`]*)`', t)
    return m.group(1).replace('\\"', '"') if m else None
def passi(src):
    i = src.find("const PASSI = ["); j = src.find("\n  ];", i)
    blocco = src[i:j]
    out = []
    for m in re.finditer(r'\{\s*id:\s*"([^"]+)"', blocco):
        k = blocco.find('{ id:', m.end()); fine = k if k > 0 else len(blocco)
        t = blocco[m.start():fine]
        ti, te = campo("titolo", t), campo("testo", t)
        if ti and te and "${" not in ti + te: out.append((m.group(1), ti, te))
    return out
log = subprocess.run(["git", "log", "--format=%H %cs", "--reverse", "--", "static/novita.js"], cwd=R, capture_output=True, text=True).stdout.split("\n")
visti = {}
for riga in filter(None, log):
    h, data = riga.split()
    src = subprocess.run(["git", "show", f"{h}:static/novita.js"], cwd=R, capture_output=True, text=True, encoding="utf-8").stdout
    for id_, ti, te in passi(src):
        if id_ not in visti: visti[id_] = {"id": id_, "data": data, "titolo": ti, "testo": te}
        else: visti[id_].update(titolo=ti, testo=te)  # l'ultima versione del testo
el = sorted(visti.values(), key=lambda v: v["data"], reverse=True)
json.dump(el, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(el))
