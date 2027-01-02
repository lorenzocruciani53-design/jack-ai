"""Aggiunge a casa_finta la raccolta di tutti i documenti che le prove fanno fare a Jack."""
p = "tests/casa_finta.py"
t = open(p, encoding="utf-8").read()
t = t.replace('def pulita():\n    """Una casa vuota, e niente di fatto prima."""\n', '''_VISTI = set()


def _raccogli():
    import hashlib, os, shutil, sys
    dove = os.environ.get("RACCOLTA")
    if not dove:
        return
    for d in (SC, DOC, DOWN):
        for p in d.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".xlsx", ".docx") and 0 < p.stat().st_size < 3_000_000:
                h = hashlib.sha1(p.read_bytes()).hexdigest()[:10]
                if h not in _VISTI:
                    _VISTI.add(h)
                    shutil.copy(p, os.path.join(dove, f"{os.path.basename(sys.argv[0])[5:-3]}__{len(_VISTI):03}__{''.join(c if c.isalnum() else '_' for c in p.stem)[:30]}{p.suffix.lower()}"))


import atexit
atexit.register(_raccogli)


def pulita():
    """Una casa vuota, e niente di fatto prima."""
    _raccogli()
''', 1)
assert "_raccogli()" in t
open(p, "w", encoding="utf-8").write(t)
