"""I pacchetti di programmazione che Jack installa senza chiedere (in Auto): i piu' usati, controllati uno per uno il 23 e il 24/12/2026.

pip, npm e gli altri eseguono quello che c'e' dentro un pacchetto gia' mentre lo installano, e chiunque ne puo' pubblicare uno,
anche con un nome quasi uguale a uno famoso («reqeusts»). Per questo un nome che non e' qui non e' vietato: si chiede, una volta.
Per aggiungerne uno: dev'essere molto usato e scritto esattamente cosi' sul sito del suo elenco (pypi.org, npmjs.com, crates.io,
nuget.org). Mai un nome che non esiste: potrebbe prenderselo chiunque.
"""
from __future__ import annotations

import re

_PYTHON = frozenset("""
aiofiles aiohttp aiosqlite alembic altair anthropic anyio apscheduler arcade arrow asgiref asyncpg attrs autopep8
babel backtrader bandit bcrypt beautifulsoup4 black bleach blinker bokeh boto3 bottle bs4 build cachetools ccxt celery
certifi cffi chardet charset-normalizer cherrypy click colorama coverage cryptography customtkinter cython dash
dateparser dearpygui deep-translator discord-py django django-cors-headers django-crispy-forms django-debug-toolbar
django-environ django-extensions django-filter django-ninja djangorestframework djangorestframework-simplejwt
dnspython docker docopt docx2txt easyocr edge-tts email-validator esptool faker fastapi feedparser filelock flake8
flask flask-bcrypt flask-cors flask-login flask-mail flask-migrate flask-socketio flask-sqlalchemy flask-wtf flet
folium fonttools fpdf fpdf2 freezegun geopandas geopy gevent gitpython google-api-python-client google-auth
google-auth-oauthlib google-cloud-storage google-genai google-generativeai googletrans gradio graphviz greenlet groq
gspread gtts gunicorn h11 h5py html5lib httpcore httpx huggingface-hub humanize hypercorn hypothesis icalendar idna
imageio imageio-ffmpeg importlib-metadata iniconfig ipykernel ipython isort itsdangerous jinja2 joblib jsonschema
jupyter jupyterlab keras keyboard kivy langchain librosa lightgbm loguru lxml lxml-html-clean manim markdown
markdown-it-py markupsafe matplotlib mediapipe mkdocs mkdocs-material mock mouse moviepy mss multidict mutagen mypy
mysql-connector-python mysqlclient networkx nicegui nltk noise notebook notion-client nuitka numba numpy openai
opencv-python opencv-python-headless openpyxl orjson packaging panda3d pandas paramiko passlib pathspec pdf2image
pdfminer-six pdfplumber peewee pendulum phonenumbers pillow pip pip-tools pipenv playwright plotly pluggy poetry
polars pre-commit prettytable prometheus-client prompt-toolkit protobuf psutil psycopg psycopg2 psycopg2-binary
pyarrow pyasn1 pyaudio pyautogui pycparser pycryptodome pydantic pydantic-settings pydub pygame pygame-ce pygetwindow
pyglet pygments pyinstaller pyjwt pylint pymongo pymupdf pymysql pynput pyodbc pyopengl pyopenssl pypdf pypdf2
pyperclip pyqt5 pyqt6 pyserial pyside6 pystray pytesseract pytest pytest-asyncio pytest-cov pytest-django pytest-mock
pytest-xdist python-dateutil python-decouple python-docx python-dotenv python-jose python-multipart python-pptx
python-slugify python-telegram-bot pytmx pyttsx3 pytube pytz pywebview pywin32 pyyaml qiskit qrcode redis reflex regex
reportlab requests requests-oauthlib responses rich ruff schedule scikit-image scikit-learn scipy scrapy seaborn
selenium sentry-sdk setuptools shapely simplejson six sniffio soupsieve spacy speechrecognition sphinx sqlalchemy
sqlmodel starlette statsmodels streamlit stripe supabase sympy ta tabulate telethon tenacity tensorflow termcolor
textblob textual tiktoken toml tomli torch torchaudio torchvision tornado tox tqdm transformers trio ttkbootstrap
tweepy twilio typer types-requests typing-extensions tzdata tzlocal ujson ultralytics unidecode urllib3 ursina uvicorn
uvloop virtualenv vpython watchdog watchfiles weasyprint webdriver-manager websocket-client websockets werkzeug wheel
whitenoise wmi wordcloud wtforms xgboost xlrd xlsxwriter xmltodict yfinance yt-dlp zipp
""".split())

_NPM = frozenset("""
acorn ajv alpinejs animejs antd apexcharts astro autoprefixer axios babel-loader babylonjs bcrypt bcryptjs
better-sqlite3 body-parser bootstrap bullmq bulma canvas chai chalk chart.js chartjs-plugin-datalabels cheerio
chokidar class-variance-authority clsx cmdk codemirror commander compression concurrently connect-mongo cookie-parser
copy-webpack-plugin cors cross-env css-loader csv-parse cypress d3 daisyui date-fns dayjs debug discord.js docx
dompurify dotenv drizzle-kit drizzle-orm ejs electron electron-builder embla-carousel-react esbuild eslint
eslint-config-next eslint-config-prettier eslint-plugin-import eslint-plugin-jsx-a11y eslint-plugin-prettier
eslint-plugin-react eslint-plugin-react-hooks eslint-plugin-react-refresh eslint-plugin-vue ethers eventemitter3
exceljs execa expo expo-router express express-rate-limit express-session express-validator fabric fast-glob fastify
file-saver firebase firebase-admin flowbite formik framer-motion fs-extra fuse.js glob globals googleapis graphql
graphql-request gsap gulp handlebars helmet highlight.js hono howler html-webpack-plugin html2canvas htmx.org
http-proxy-middleware http-server husky i18next idb immer input-otp inquirer ioredis jest jest-environment-jsdom jimp
joi jose jquery js-cookie jsdom json-server jsonwebtoken jspdf jszip knex koa konva ky leaflet less lint-staged lit
live-server localforage lodash lodash-es lottie-react lottie-web lucide lucide-react lucide-vue-next luxon mapbox-gl
maplibre-gl markdown-it marked matter-js mitt mobx mocha moment monaco-editor mongodb mongoose morgan motion msw
multer mysql2 nanoid nativewind next next-auth next-intl next-themes node-cron node-fetch nodemailer nodemon nuxt
openai ora p5 papaparse parcel passport passport-jwt passport-local pdf-lib pdfjs-dist pdfkit pg phaser pinia pino
pixi.js playwright pm2 polished postcss postcss-import preact prettier prettier-plugin-tailwindcss prisma prismjs
prop-types puppeteer qrcode qrcode.react qs quill ramda react react-beautiful-dnd react-bootstrap react-chartjs-2
react-day-picker react-dom react-dropzone react-hook-form react-hot-toast react-i18next react-icons react-is
react-leaflet react-markdown react-native react-native-gesture-handler react-native-reanimated
react-native-safe-area-context react-native-screens react-native-svg react-native-web react-player react-query
react-redux react-resizable-panels react-router react-router-dom react-scripts react-select react-spring react-table
react-toastify react-transition-group recharts redis redux redux-thunk reflect-metadata rehype-raw remark-gfm
reveal.js rollup rxjs sass sass-loader sequelize serve serve-static sharp simple-git socket.io socket.io-client
solid-js sonner sqlite3 stripe style-loader styled-components supertest svelte svelte-check sweetalert2 swiper swr
tailwind-merge tailwindcss tailwindcss-animate telegraf terser terser-webpack-plugin three tone ts-jest ts-loader
ts-node tslib tsup tsx turbo tw-animate-css type-fest typeorm typescript typescript-eslint undici uuid validator vaul
vite vite-plugin-pwa vite-tsconfig-paths vitest vue vue-i18n vue-router vue-tsc vuetify vuex wavesurfer.js webpack
webpack-bundle-analyzer webpack-cli webpack-dev-server whatsapp-web.js winston workbox-window ws xlsx yargs yup zod
zustand
""".split())
# Le case di npm (@nome/...): dentro ci pubblica solo chi le ha.
_CASE_NPM = frozenset("""
@angular @anthropic-ai @apollo @astrojs @auth @aws-sdk @azure @babel @capacitor @chakra-ui @clerk @commitlint
@discordjs @dnd-kit @electron @electron-forge @emotion @esbuild @eslint @expo @faker-js @fastify @firebase
@floating-ui @fontsource @fontsource-variable @fortawesome @fullcalendar @google @google-cloud @graphql-tools
@headlessui @heroicons @hono @hookform @iconify @ionic @jest @langchain @lexical @lit @mantine @mapbox @mdx-js @mui
@neondatabase @nestjs @next @nivo @nuxt @nuxtjs @octokit @openai @parcel @pinia @playwright @popperjs @prisma
@radix-ui @react-native @react-native-async-storage @react-native-community @react-navigation @react-spring
@react-three @reduxjs @remix-run @remotion @rollup @sentry @shopify @socket.io @storybook @stripe @supabase @sveltejs
@swc @tabler @tailwindcss @tanstack @tensorflow @testing-library @tiptap @trpc @tsconfig @turf @types
@typescript-eslint @vercel @visx @vitejs @vitest @vue @vueuse @webpack-cli @xstate @xyflow
""".split())
# «npm init X» e «npx create-X» scaricano e avviano il programma create-X.
_CREATORI = frozenset("""
astro docusaurus electron-app expo expo-app gatsby hono jest next-app nuxt nuxt-app nx-workspace payload-app
playwright preact qwik react-app react-native-app react-router redwood-app remix rsbuild rspack slidev solid strapi
strapi-app svelte t3-app tauri-app turbo vite vue
""".split())
_RUST = frozenset("""
actix-web anyhow async-trait axum base64 bevy bincode bitflags bytes cc chrono clap colored criterion crossbeam
crossterm csv dashmap diesel dotenvy eframe egui env-logger futures ggez glam hex http hyper iced image indicatif
itertools js-sys lazy-static libc log macroquad nalgebra ndarray nix nom num num-traits once-cell parking-lot
proc-macro2 proptest prost quote rand ratatui rayon redis regex reqwest rocket rusqlite sdl2 serde serde-json
serde-yaml sha2 sqlx syn tauri tempfile thiserror tokio toml tonic tower tower-http tracing tracing-subscriber url
uuid walkdir warp wasm-bindgen web-sys wgpu windows winit
""".split())
_NET = frozenset("""
automapper avalonia avalonia.desktop bogus closedxml coverlet.collector csvhelper dapper epplus fluentassertions
fluentvalidation humanizer mediatr mongodb.driver monogame.framework.desktopgl moq mysqlconnector newtonsoft.json
npgsql npgsql.entityframeworkcore.postgresql nsubstitute nunit nunit3testadapter opentk polly
pomelo.entityframeworkcore.mysql raylib-cs restsharp serilog serilog.aspnetcore serilog.sinks.console
serilog.sinks.file sixlabors.imagesharp spectre.console stackexchange.redis swashbuckle.aspnetcore xunit
xunit.runner.visualstudio
""".split())
_VERSIONE_NPM = r"(?:@[\^~]?[\w.*+-]+)?"
_NOME_NPM = re.compile(r"((?:@[\w.-]+/)?[\w.-]+)" + _VERSIONE_NPM)
_NOME_PIP = re.compile(r"([a-z0-9][\w.-]*?)(?:\[[\w,.-]*\])?(?:(?:[=~!<>]=|===|[<>])[\w.*+!,<>=~-]*)?", re.IGNORECASE)


def python(nome: str) -> bool:
    """«flask», «Flask==3.0», «fastapi[all]>=0.115,<1»."""
    m = _NOME_PIP.fullmatch(nome)
    return bool(m) and re.sub(r"[-_.]+", "-", m[1]).lower() in _PYTHON


def npm(nome: str) -> bool:
    """«react», «vite@5», «@types/node», «@supabase/supabase-js@latest»."""
    m = _NOME_NPM.fullmatch(nome)
    return bool(m) and (m[1] in _NPM or ("/" in m[1] and m[1].split("/", 1)[0] in _CASE_NPM))


def creatore(nome: str) -> bool:
    """Il nome dopo «npm init» o dopo «create-»: «vite@latest», «next-app»."""
    m = _NOME_NPM.fullmatch(nome)
    return bool(m) and (m[1] in _CREATORI or m[1] == "@eslint/config")


def rust(nome: str) -> bool:
    return nome.split("@", 1)[0].replace("_", "-") in _RUST


def dotnet(nome: str) -> bool:
    """Microsoft.* e System.* su nuget.org li puo' pubblicare solo Microsoft."""
    return nome.lower() in _NET or bool(re.fullmatch(r"(?:microsoft|system)(?:\.\w+)+", nome.lower()))
