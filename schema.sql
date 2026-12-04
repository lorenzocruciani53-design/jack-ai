-- Da eseguire una volta nell'SQL editor di Supabase (Project > SQL editor).
-- Se avevi già la vecchia tabella "messages" senza conversation_id, cancellala
-- prima di rieseguire questo schema (drop table if exists messages;) - i vecchi
-- messaggi non sono recuperabili nella nuova struttura a conversazioni.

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
