// Le pagine di passaggio (app/rotte_accesso.py: «Torna nell'app di Jack», chi entra al posto di un altro): dopo un attimo si va avanti da
// soli, come toccando il pulsante.
setTimeout(() => { location.href = document.getElementById("torna").getAttribute("href"); }, 300);
