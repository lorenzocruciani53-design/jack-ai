-- Da eseguire una volta nell'SQL editor di Supabase (Project > SQL editor).
create table if not exists messages (
  id bigint generated always as identity primary key,
  username text not null,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  created_at timestamptz not null default now()
);

create index if not exists messages_username_idx on messages (username, created_at);
