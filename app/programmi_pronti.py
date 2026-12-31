"""Piccoli programmi gia' provati, per chi li chiede in chat e non sa programmare (31/12/2026).

«Un programma che rinomina le foto con la data»: tre volte su tre quello scritto dall'AI gratuita non trovava le foto o leggeva la data sbagliata. Questo e' stato provato
su Windows, con PowerShell 5.1: due foto nello stesso secondo, un nome gia' preso, parentesi quadre nel nome, una foto senza data. Solo regole, niente AI."""
from __future__ import annotations

import re

from . import campi

FOTO = r"""Add-Type -AssemblyName System.Drawing
$cambi = @(); $presi = @{}
Get-ChildItem -File | Where-Object { $_.Extension -match '^\.(jpe?g|tiff?)$' } | Sort-Object Name | ForEach-Object {
  $data = $null
  try {
    $flusso = [IO.File]::OpenRead($_.FullName)
    $foto = [Drawing.Image]::FromStream($flusso, $false, $false)
    $testo = [Text.Encoding]::ASCII.GetString($foto.GetPropertyItem(36867).Value).Trim([char]0, ' ')
    $data = [datetime]::ParseExact($testo, 'yyyy:MM:dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
  } catch {} finally { if ($foto) { $foto.Dispose(); $foto = $null }; if ($flusso) { $flusso.Dispose(); $flusso = $null } }
  if ($data) {
    $base = $data.ToString('yyyy-MM-dd_HH-mm-ss'); $nome = $base + $_.Extension; $n = 2
    while ($presi[$nome] -or ((Test-Path -LiteralPath $nome) -and $nome -ne $_.Name)) { $nome = "${base}_$n" + $_.Extension; $n++ }
    $presi[$nome] = $true
    if ($nome -ne $_.Name) { $cambi += [pscustomobject]@{ Prima = $_.Name; Dopo = $nome } }
  } else { Write-Host "Senza data di scatto, resta com'e': $($_.Name)" }
}
$cambi | Format-Table -AutoSize | Out-Host
if ($cambi.Count -and (Read-Host "Rinomino $($cambi.Count) foto? Scrivi si") -match '^s') {
  $cambi | ForEach-Object { Rename-Item -LiteralPath $_.Prima -NewName $_.Dopo }; Write-Host 'Fatto.'
} else { Write-Host 'Non ho cambiato niente.' }"""

_FOTO = re.compile(r"\b(?:rinomin\w+|cambi\w+ (?:il )?nom[ei]|dare il nome)\b(?=[^?]*\b(?:foto|fotografie|immagini)\b)(?=[^?]*\b(?:data|giorno|quando sono state)\b)")
_PROGRAMMA = re.compile(r"\b(?:programm(?:a|ino)|script|codice|powershell|comando)\b")
_NO = re.compile(r"\b(?:python|mac|macbook|linux|ubuntu|android|iphone|javascript|bash|excel|video|come funziona)\b")


def risposta(chiesto) -> str:
    """La risposta intera, "" se non e' una di queste richieste."""
    piano = campi._piatto(chiesto) if isinstance(chiesto, str) and 20 <= len(chiesto) <= 500 else ""
    if not (_FOTO.search(piano) and _PROGRAMMA.search(piano)) or _NO.search(piano):
        return ""
    return ("Ecco il programma: dà a ogni foto la data e l'ora dello scatto, per esempio `2024-05-12_14-30-05.jpg`. Va su Windows, senza installare niente.\n\n"
            "1. Copia la cartella delle foto, e la prima volta provalo sulla copia.\n"
            "2. Apri la cartella, clicca sulla barra in alto dove c'è il percorso, scrivi `powershell` e premi Invio.\n"
            "3. Incolla tutto il codice qui sotto e premi Invio.\n"
            "4. Vedi l'elenco dei nomi nuovi: se va bene scrivi `si`, se no premi Invio e non cambia niente.\n\n"
            f"```powershell\n{FOTO}\n```\n\n"
            "Funziona con le foto JPG e TIFF. Quelle senza data di scatto, come spesso quelle arrivate da WhatsApp, restano com'erano.")
