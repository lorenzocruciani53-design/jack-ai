-- Da eseguire una volta nell'SQL editor di Supabase (Project > SQL editor).
-- Se avevi già la vecchia tabella "messages" senza conversation_id, cancellala
-- prima di rieseguire questo schema (drop table if exists messages;) - i vecchi
-- messaggi non sono recuperabili nella nuova struttura a conversazioni.
-- Se il progetto esisteva già prima della gestione account per gli utenti, basta
-- eseguire di nuovo questo file: "create table if not exists" non toccherà le
-- tabelle conversations/messages già esistenti, aggiungerà solo "users".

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
  created_at timestamptz not null default now()
);

create index if not exists conversations_username_idx on conversations (username, updated_at desc);
create index if not exists messages_conversation_idx on messages (conversation_id, created_at);

-- Account creati dai 2 sviluppatori (i 2 sviluppatori restano fissi nelle variabili
-- d'ambiente, non sono in questa tabella). password_hash può essere nullo: se l'utente
-- entra tramite link di invito e non ha ancora scelto una password, può farlo al primo
-- accesso (vedi password_impostata).
create table if not exists users (
  username text primary key,
  password_hash text,
  password_impostata boolean not null default false,
  stato text not null default 'attivo' check (stato in ('attivo', 'bloccato')),
  bloccato_fino timestamptz,
  limite_messaggi_giorno integer default 40,
  creato_da text not null,
  invito_token text unique,
  invito_scade timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists users_invito_token_idx on users (invito_token);
