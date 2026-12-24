#!/usr/bin/env bash
# Mette dei file in un rilascio di Jack su GitHub, al posto di quelli di prima. Lo lanciano i lavori «pubblica» delle build, gli unici che
# possono scrivere nel progetto: qui si usa solo il programma di GitHub (gh), nessun pezzo di altri.
#   scripts/pubblica_rilascio.sh <rilascio> <titolo> <testo> <true|false: e' quello in evidenza> <file>...
# Prima arrivano tutti con un nome provvisorio («arrivo-...»), poi ognuno prende il posto del suo, nell'ordine in cui sono scritti: per
# ultimo quello che dice agli altri «c'e' una versione nuova». Se cade la rete, o una versione piu' nuova ferma questa a meta', resta in
# giro il Jack di prima, intero: «upload --clobber» invece lo toglie subito, e finche' il nuovo non e' arrivato chi scarica trova il vuoto.
set -euo pipefail
rilascio=$1 titolo=$2 testo=$3 evidenza=$4
shift 4

# Prima di toccare qualcosa: ci sono tutti? Se ne manca uno resta in giro il Jack di prima, intero.
[ $# -gt 0 ] || { echo "::error::Nessun file da pubblicare in $rilascio."; exit 1; }
for file in "$@"; do
  [ -s "$file" ] || { echo "::error::Manca $file: in $rilascio non si pubblica niente."; exit 1; }
done

riprova() {  # <pausa> <comando>...   ogni tanto GitHub non risponde
  local pausa=$1 volta
  shift
  for volta in 1 2 3; do
    if "$@"; then return 0; fi
    [ "$volta" -eq 3 ] || sleep "${ATTESA:-$pausa}"
  done
  return 1
}

dove() {  # «indirizzo byte» di un file del rilascio; niente se non c'e'
  gh release view "$rilascio" --json assets -q ".assets[] | select(.name == \"$1\") | \"\(.apiUrl) \(.size)\""
}

arrivato() {  # <file> <nome>   c'e' tutto?
  local voce
  voce=$(dove "$2") && [ "${voce##* }" = "$(($(wc -c < "$1")))" ]
}

scambia() {  # <nome>   via quello di prima, e quello arrivato prende il suo nome: un attimo
  local nuovo vecchio
  nuovo=$(dove "arrivo-$1") && vecchio=$(dove "$1") || return 1
  if [ -z "$nuovo" ]; then [ -n "$vecchio" ]; return; fi  # fatto alla volta di prima: si era persa solo la risposta
  if [ -n "$vecchio" ]; then gh api -X DELETE "${vecchio% *}" > /dev/null || return 1; fi
  gh api -X PATCH "${nuovo% *}" -f "name=$1" > /dev/null
}

if gh release view "$rilascio" > /dev/null 2>&1; then
  gh release edit "$rilascio" --title "$titolo" --notes "$testo" --latest="$evidenza" > /dev/null
else
  gh release create "$rilascio" --title "$titolo" --notes "$testo" --latest="$evidenza" --target "$GITHUB_SHA" > /dev/null
fi

arrivo=$(mktemp -d)
trap 'rm -rf "$arrivo"' EXIT
for file in "$@"; do
  nome=arrivo-${file##*/}
  cp "$file" "$arrivo/$nome"
  { riprova 15 gh release upload "$rilascio" "$arrivo/$nome" --clobber && riprova 5 arrivato "$file" "$nome"; } ||
    { echo "::error::$file non e' arrivato in $rilascio: resta quello di prima."; exit 1; }
done

trap '' INT TERM  # chi ci ferma aspetta qualche secondo: lo scambio cominciato finisce
for file in "$@"; do
  { riprova 2 scambia "${file##*/}" && riprova 2 arrivato "$file" "${file##*/}"; } ||
    { echo "::error::${file##*/} non ha preso il suo posto in $rilascio."; exit 1; }
  echo "$rilascio: pubblicato ${file##*/} ($(wc -c < "$file") byte)"
done
