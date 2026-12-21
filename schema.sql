-- Tutte le tabelle di Jack (controllate col codice il 21/12/2026: 12 tabelle, nient'altro). Serve anche a creare
-- da zero il database del «Jack di prova» (docs/jack_di_prova.md): progetto Supabase nuovo > SQL Editor > incolla
-- tutto questo file > Run. Su un database nuovo va bene cosi' com'e', le note qui sotto valgono solo per i database vecchi.
-- Quando si aggiunge una tabella o una colonna nel codice, va aggiunta anche qui (e in app/backup.py, TABELLE_COPIA).
--
-- Da eseguire una volta nell'SQL editor di Supabase (Project > SQL editor).
-- Se avevi già la vecchia tabella "messages" senza conversation_id, cancellala
-- prima di rieseguire questo schema (drop table if exists messages;) - i vecchi
-- messaggi non sono recuperabili nella nuova struttura a conversazioni.
-- Se il progetto esisteva già prima della gestione account per gli utenti, basta
-- eseguire di nuovo questo file: "create table if not exists" non toccherà le
-- tabelle conversations/messages già esistenti, aggiungerà solo "users".
-- Se avevi già creato "users" nella versione precedente (senza ruolo/email/reset),
-- cancellala e rieseguila (drop table if exists users;): nessun account reale era
-- ancora stato creato in quella fase, va bene ripartire da zero.

create table if not exists conversations (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  title text not null default 'Nuova chat',
  title_locked boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists messages (
  id bigint generated always as identity primary key,
  conversation_id uuid not null references conversations(id) on delete cascade,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  durata_secondi real,
  -- Passi fatti per arrivare alla risposta (es. "Cerco sul web...") e fonti trovate,
  -- per poterli ri-mostrare nel riepilogo "Procedimenti" anche riapendo una chat vecchia.
  -- {"passi": [...], "fonti": [{"titolo":..., "url":...}, ...]}. Nullo per i messaggi
  -- creati prima di questa colonna (e per quelli dell'utente: non si applica).
  extra jsonb,
  created_at timestamptz not null default now()
);
-- Se la tabella messages esisteva già da prima di questa colonna: la aggiunge senza
-- toccare le righe esistenti (restano con extra = null, va bene).
alter table messages add column if not exists extra jsonb;

create index if not exists conversations_username_idx on conversations (username, updated_at desc);
create index if not exists messages_conversation_idx on messages (conversation_id, created_at);

-- Tutti gli account, tutti uguali (ognuno si registra da solo). Le colonne ruolo,
-- limite_messaggi_giorno, creato_da e invito_* vengono dalla versione con gli account
-- sviluppatore: restano per compatibilita' con i database gia' creati ma l'app non le usa.
-- stato = 'bloccato' (messo a mano dal database) sospende un account.
create table if not exists users (
  username text primary key,
  password_hash text,
  deve_cambiare_password boolean not null default true,
  ruolo text not null default 'utente' check (ruolo in ('sviluppatore', 'utente')),
  email text,
  stato text not null default 'attivo' check (stato in ('attivo', 'bloccato')),
  bloccato_fino timestamptz,
  limite_messaggi_giorno integer default 40,
  creato_da text not null,
  invito_token text unique,
  invito_scade timestamptz,
  reset_token text unique,
  reset_scade timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists users_invito_token_idx on users (invito_token);
create index if not exists users_reset_token_idx on users (reset_token);
create index if not exists users_email_idx on users (email);

-- Profilo utente a lungo termine: fatti che Jack ricorda su una persona anche
-- passando da una conversazione all'altra (non solo dentro la stessa chat).
-- Jack li scrive da solo quando l'utente condivide qualcosa degno di nota
-- (es. preferenze), e può "dimenticarli" su richiesta.
create table if not exists memorie_utente (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  testo text not null,
  created_at timestamptz not null default now()
);

create index if not exists memorie_utente_username_idx on memorie_utente (username, created_at);

-- Media generati da Jack (immagini e brevi video) salvati in base64, così
-- restano disponibili anche dopo un riavvio del server. Se non usi Supabase,
-- i media vivono solo in memoria e si perdono al riavvio.
create table if not exists media (
  id text primary key,
  username text not null,
  content_type text not null,
  dati_base64 text not null,
  created_at timestamptz not null default now()
);

create index if not exists media_username_idx on media (username, created_at);

-- Progetti, chat fissate e chat/progetti bloccati con PIN.
-- (alter ... if not exists: si può rieseguire senza perdere nulla.)
create table if not exists projects (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  name text not null,
  instructions text not null default '',
  pinned boolean not null default false,
  locked boolean not null default false,
  created_at timestamptz not null default now()
);
create index if not exists projects_username_idx on projects (username, created_at);

alter table conversations add column if not exists pinned boolean not null default false;
alter table conversations add column if not exists locked boolean not null default false;
alter table conversations add column if not exists project_id uuid references projects(id) on delete set null;
-- Segnalazioni mandate dall'app (Impostazioni > Assistenza > Segnala un problema).
create table if not exists segnalazioni (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  tipo text not null default 'problema',
  testo text not null,
  dove text not null default '',
  creata_at timestamptz not null default now()
);
create index if not exists segnalazioni_utente on segnalazioni(username, creata_at);
alter table segnalazioni enable row level security;
-- Chat archiviate: fuori dall'elenco, si ritrovano in Impostazioni > Chat.
alter table conversations add column if not exists archived boolean not null default false;
create index if not exists conversations_project_idx on conversations (project_id);

alter table users add column if not exists pin_hash text;

-- Piani (gratis, plus, pro, max): vuoto = gratis. Lo aggiornera' il webhook dei pagamenti.
alter table users add column if not exists piano text not null default 'gratis';

-- Jack Code: un progetto di tipo «codice» ha i suoi file, uno per riga.
alter table projects add column if not exists tipo text not null default 'chat';
create table if not exists file_codice (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references projects(id) on delete cascade,
  username text not null,
  percorso text not null,
  contenuto text not null default '',
  aggiornato_at timestamptz not null default now(),
  unique (project_id, percorso)
);
create index if not exists file_codice_progetto_idx on file_codice (project_id);
alter table file_codice enable row level security;

-- Accesso con Google e Apple: l'identificativo fisso che danno per ogni persona.
alter table users add column if not exists google_sub text unique;
alter table users add column if not exists apple_sub text unique;

-- Conferma dell'email con un link (vuoto = account di prima, conta come confermato).
alter table users add column if not exists email_confermata boolean;
alter table users add column if not exists conferma_token text unique;
alter table users add column if not exists conferma_scade timestamptz;
alter table users add column if not exists email_in_attesa text;

-- Sicurezza: blocca l'accesso diretto al database a chi conosce solo la chiave pubblica
-- ("anon"). Jack usa la chiave segreta "service_role", che questa regola non limita.
alter table conversations enable row level security;
alter table messages enable row level security;
alter table users enable row level security;
alter table memorie_utente enable row level security;
alter table media enable row level security;
alter table projects enable row level security;

-- Preferenze per utente (funzioni attive, siti consentiti, stile delle risposte).
create table if not exists preferenze_utente (
  username text primary key,
  dati jsonb not null default '{}'::jsonb
);
alter table preferenze_utente enable row level security;

create table if not exists promemoria (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  testo text not null,
  quando timestamptz not null,
  notificato boolean not null default false,
  creato_at timestamptz not null default now()
);
alter table promemoria enable row level security;

create table if not exists condivisioni (
  token text primary key,
  conv_id uuid not null references conversations(id) on delete cascade,
  username text not null,
  creato_at timestamptz not null default now()
);
alter table condivisioni enable row level security;

create table if not exists push_sottoscrizioni (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  endpoint text not null unique,
  p256dh text not null,
  auth text not null,
  creato_at timestamptz not null default now()
);
alter table push_sottoscrizioni enable row level security;

-- Indici per le letture piu' frequenti (20/12): senza, con molti utenti ogni lettura scorre tutta la tabella.
-- Si possono eseguire anche su un database gia' in uso: «if not exists» non tocca quelli che ci sono gia'.
create index if not exists promemoria_utente_idx on promemoria (username, quando);
create index if not exists promemoria_da_mandare_idx on promemoria (quando) where notificato = false;
create index if not exists push_sottoscrizioni_utente_idx on push_sottoscrizioni (username);
create index if not exists condivisioni_utente_idx on condivisioni (username, conv_id);

-- Email unica (due registrazioni nello stesso istante creavano due account). Prima controlla che questa dia 0 righe:
--   select lower(email), count(*) from users where email is not null group by 1 having count(*) > 1;
-- poi esegui:
create unique index if not exists users_email_unica on users (lower(email)) where email is not null;
