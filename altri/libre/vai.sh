set +e
python altri/libre/raccogli.py
export RACCOLTA="$PWD/raccolta"; mkdir -p raccolta pdf
(sudo apt-get update -qq; sudo apt-get install -y -qq --no-install-recommends libreoffice-calc libreoffice-writer poppler-utils fonts-liberation > /dev/null 2>&1; echo "libre $?") &
cd tests
ls test_*.py | while read t; do grep -q casa_finta $t && grep -qE "\.xlsx|\.docx|Word|Excel" $t && ! grep -qE "pagina_vera|pilota" $t && echo $t; done | xargs -P 4 -I{} timeout 240 python {} > /dev/null 2>&1
cd ..
wait
echo "documenti: $(ls raccolta | wc -l)"
(cd altri/libre/controlla && dotnet build -c Release -o ../fatto > ../build.txt 2>&1 || tail -20 ../build.txt)
dotnet altri/libre/fatto/controlla.dll raccolta > regole.txt 2>&1
echo "regole: buoni $(grep -c ^BUONO regole.txt), male $(grep ^MALE regole.txt | cut -d'|' -f1 | sort -u | wc -l), rotti $(grep -c ^ROTTO regole.txt)"
grep -v ^BUONO regole.txt | head -400
ls raccolta/* | xargs -P 3 -n 25 sh -c 'soffice -env:UserInstallation=file:///tmp/lo_$$ --headless --convert-to pdf --outdir pdf "$@" > /dev/null 2>&1' x
for f in raccolta/*; do b=$(basename "${f%.*}"); [ -s "pdf/$b.pdf" ] || echo "NON SI APRE $(basename $f)"; done
echo "pdf: $(ls pdf | wc -l)"
mkdir -p uscita/foto uscita/doc
for b in $(ls raccolta | grep -E "^(colori_nel_foglio|foto_nei_documenti|fila_b|foglio_uguale|foglio_nuovo|scritta_nel_foglio|grafico_nel_foglio|bibliografia_in_ordine|dare_del_lei|da_modello|lavori_normali)__" ); do n=${b%.*}; pdftoppm -png -r 45 -l 2 "pdf/$n.pdf" "uscita/foto/$n" 2>/dev/null; done
grep -v ^BUONO regole.txt | cut -d' ' -f2 | sort -u | head -60 | while read n; do cp "raccolta/$n" uscita/doc/; done
ls uscita/foto | wc -l
