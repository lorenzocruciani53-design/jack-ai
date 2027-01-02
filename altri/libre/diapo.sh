set +e
python altri/libre/diapo.py
(sudo apt-get update -qq; sudo apt-get install -y -qq --no-install-recommends libreoffice-calc libreoffice-impress poppler-utils fonts-liberation > /dev/null 2>&1; echo "libre $?")
mkdir -p pdf uscita/foto
for f in raccolta/*; do soffice --headless --convert-to pdf --outdir pdf "$f" > /dev/null 2>&1; done
for f in pdf/*.pdf; do pdftoppm -png -r 50 "$f" "uscita/foto/$(basename ${f%.pdf})"; done
ls uscita/foto
