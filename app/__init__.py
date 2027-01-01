"""Jack."""
import re

# Python tiene pronte 512 ricerche nel testo e poi le ricostruisce da capo; Jack ne usa migliaia, e un messaggio ogni tanto aspettava fino a 230 ms
# invece di 60 (misurato l'1/1/2027, con 2 MB di memoria in piu'). Se un Python nuovo toglie il limite, qui non succede niente.
if isinstance(getattr(re, "_MAXCACHE", None), int):
    re._MAXCACHE = max(re._MAXCACHE, 6000)
