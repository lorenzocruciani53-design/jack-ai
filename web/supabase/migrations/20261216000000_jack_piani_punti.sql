-- =============================================================================
-- Jack · Piani, punti a finestra mobile di 5 ore, chat e messaggi
-- =============================================================================
-- Da eseguire nell'SQL editor di Supabase (o con `supabase db push`).
-- Il file si può rieseguire: crea solo ciò che manca e aggiorna le funzioni.
--
-- NOTA: la tabella dei messaggi si chiama `chat_messages` e non `messages`,
-- perché il Jack in Python usa già una tabella `messages` con un'altra
-- struttura. Nello stesso progetto Supabase le due andrebbero in conflitto.
--
-- Regole di sicurezza:
--   * L'utente (ruolo `authenticated`) può solo LEGGERE profilo, punti e
--     storico: niente UPDATE su punti/piano. Solo il server li modifica, con la
--     service role key, tramite le funzioni qui sotto.
--   * Lo scalo dei punti avviene in UNA funzione che blocca la riga del profilo
--     (SELECT ... FOR UPDATE): due richieste in parallelo non possono spendere
--     gli stessi punti.
--   * Ogni addebito ha un `request_id` univoco: se il server riprova la stessa
--     richiesta, i punti non vengono scalati due volte.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. Piani
-- -----------------------------------------------------------------------------
-- L'ordine dei valori conta: Postgres confronta gli enum nell'ordine in cui
-- sono dichiarati, quindi 'free' < 'plus' < 'pro' < 'max'.
do $$
begin
  create type public.jack_plan as enum ('free', 'plus', 'pro', 'max');
exception
  when duplicate_object then null;
end $$;

-- Limiti per piano: è la fonte di verità usata dallo scalo dei punti.
-- (lib/jack/plans.ts ha gli stessi numeri per l'interfaccia: tenerli allineati.)
create table if not exists public.plan_limits (
  plan              public.jack_plan primary key,
  points_per_window integer not null check (points_per_window > 0),
  window_hours      integer not null default 5 check (window_hours > 0)
);

insert into public.plan_limits (plan, points_per_window, window_hours) values
  ('free',   30, 5),
  ('plus',  200, 5),
  ('pro',  1000, 5),
  ('max',  3000, 5)
on conflict (plan) do update
  set points_per_window = excluded.points_per_window,
      window_hours      = excluded.window_hours;


-- -----------------------------------------------------------------------------
-- 2. Profili utente
-- -----------------------------------------------------------------------------
create table if not exists public.users_profiles (
  id                     uuid primary key references auth.users (id) on delete cascade,
  email                  text,
  display_name           text,
  plan                   public.jack_plan not null default 'free',
  -- Punti del piano rimasti nella finestra corrente.
  points_remaining       integer not null default 30 check (points_remaining >= 0),
  -- Quando la finestra di 5 ore scade e i punti tornano al massimo.
  -- NULL = serbatoio pieno, timer fermo: parte al primo messaggio.
  window_reset_at        timestamptz,
  -- Punti "Turbo Ricarica" comprati: non scadono e si usano dopo quelli del piano.
  extra_points           integer not null default 0 check (extra_points >= 0),
  stripe_customer_id     text unique,
  stripe_subscription_id text unique,
  subscription_status    text,          -- active, trialing, past_due, canceled...
  current_period_end     timestamptz,
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now()
);


-- -----------------------------------------------------------------------------
-- 3. Chat e messaggi
-- -----------------------------------------------------------------------------
create table if not exists public.chats (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references public.users_profiles (id) on delete cascade,
  title      text not null default 'Nuova chat' check (char_length(title) <= 200),
  model      text,
  archived   boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists chats_user_updated_idx
  on public.chats (user_id, updated_at desc);

create table if not exists public.chat_messages (
  id                bigint generated always as identity primary key,
  chat_id           uuid not null references public.chats (id) on delete cascade,
  -- Copiato dalla chat da un trigger (non si può falsificare): serve alle
  -- policy RLS per non fare una join su ogni lettura.
  user_id           uuid not null references public.users_profiles (id) on delete cascade,
  role              text not null check (role in ('system', 'user', 'assistant', 'tool')),
  content           text not null default '',
  model             text,
  points_charged    integer not null default 0 check (points_charged >= 0),
  prompt_tokens     integer,
  completion_tokens integer,
  cost_usd          numeric(12, 6),
  request_id        text,
  status            text not null default 'complete'
                    check (status in ('streaming', 'complete', 'error')),
  metadata          jsonb not null default '{}'::jsonb,
  created_at        timestamptz not null default now()
);

create index if not exists chat_messages_chat_created_idx
  on public.chat_messages (chat_id, created_at);
create index if not exists chat_messages_user_created_idx
  on public.chat_messages (user_id, created_at desc);


-- -----------------------------------------------------------------------------
-- 4. Registro dei punti (addebiti, rimborsi, ricariche, cambi piano)
-- -----------------------------------------------------------------------------
create table if not exists public.points_ledger (
  id              bigint generated always as identity primary key,
  user_id         uuid not null references public.users_profiles (id) on delete cascade,
  -- Chiave di idempotenza: la stessa operazione non può essere registrata due volte.
  request_id      text not null unique,
  kind            text not null check (kind in ('charge', 'refund', 'topup', 'plan_change')),
  points_plan     integer not null default 0,   -- punti del piano mossi
  points_extra    integer not null default 0,   -- punti extra mossi
  model           text,
  chat_id         uuid references public.chats (id) on delete set null,
  -- Finestra attiva al momento dell'addebito: serve per decidere se un
  -- rimborso dei punti del piano ha ancora senso.
  window_reset_at timestamptz,
  metadata        jsonb not null default '{}'::jsonb,
  created_at      timestamptz not null default now()
);

create index if not exists points_ledger_user_created_idx
  on public.points_ledger (user_id, created_at desc);


-- -----------------------------------------------------------------------------
-- 5. Eventi Stripe già elaborati (idempotenza del webhook)
-- -----------------------------------------------------------------------------
create table if not exists public.stripe_events (
  id           text primary key,          -- evt_...
  type         text not null,
  processed_at timestamptz not null default now()
);


-- -----------------------------------------------------------------------------
-- 6. Trigger
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists users_profiles_updated_at on public.users_profiles;
create trigger users_profiles_updated_at
  before update on public.users_profiles
  for each row execute function public.set_updated_at();

drop trigger if exists chats_updated_at on public.chats;
create trigger chats_updated_at
  before update on public.chats
  for each row execute function public.set_updated_at();

-- Nuovo utente in Supabase Auth -> profilo Free con il serbatoio pieno.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.users_profiles (id, email, display_name, plan, points_remaining)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name'),
    'free',
    (select points_per_window from public.plan_limits where plan = 'free')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Utenti già registrati prima di questo schema: profilo Free.
insert into public.users_profiles (id, email, plan, points_remaining)
select u.id, u.email, 'free', (select points_per_window from public.plan_limits where plan = 'free')
from auth.users u
on conflict (id) do nothing;

-- Il messaggio prende sempre il proprietario della sua chat e la chat sale
-- in cima alla lista.
create or replace function public.chat_messages_before_insert()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_owner uuid;
begin
  select user_id into v_owner from public.chats where id = new.chat_id;
  if v_owner is null then
    raise exception 'Chat % inesistente', new.chat_id using errcode = '23503';
  end if;
  new.user_id := v_owner;
  update public.chats set updated_at = now() where id = new.chat_id;
  return new;
end;
$$;

drop trigger if exists chat_messages_before_insert on public.chat_messages;
create trigger chat_messages_before_insert
  before insert on public.chat_messages
  for each row execute function public.chat_messages_before_insert();


-- -----------------------------------------------------------------------------
-- 7. Funzioni dei punti
-- -----------------------------------------------------------------------------

-- Stato effettivo dei punti, con la finestra scaduta già considerata ricaricata
-- (in sola lettura: non scrive nulla).
create or replace function public.get_points_status(p_user_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_profile public.users_profiles%rowtype;
  v_max     integer;
begin
  select * into v_profile from public.users_profiles where id = p_user_id;
  if not found then
    return null;
  end if;

  select points_per_window into v_max from public.plan_limits where plan = v_profile.plan;

  if v_profile.window_reset_at is not null and v_profile.window_reset_at <= now() then
    v_profile.points_remaining := v_max;
    v_profile.window_reset_at  := null;
  end if;

  return jsonb_build_object(
    'plan',             v_profile.plan,
    'points_remaining', least(v_profile.points_remaining, v_max),
    'points_max',       v_max,
    'extra_points',     v_profile.extra_points,
    'window_reset_at',  v_profile.window_reset_at
  );
end;
$$;

-- Versione per il browser: legge solo i punti dell'utente collegato.
create or replace function public.my_points_status()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $$
  select public.get_points_status((select auth.uid()));
$$;


-- Controllo + scalo atomico dei punti.
--   p_cost        punti da scalare (già calcolati dal server con i moltiplicatori)
--   p_request_id  chiave univoca della richiesta (idempotenza)
--   p_min_plan    piano minimo richiesto da modello e funzioni: ricontrollato
--                 qui, sotto lock, anche se il server l'ha già verificato.
-- Restituisce sempre un jsonb con `ok` true/false; non solleva eccezioni per i
-- casi previsti (punti finiti, piano insufficiente).
create or replace function public.consume_points(
  p_user_id    uuid,
  p_cost       integer,
  p_request_id text,
  p_min_plan   public.jack_plan default 'free',
  p_model      text default null,
  p_chat_id    uuid default null,
  p_metadata   jsonb default '{}'::jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_profile    public.users_profiles%rowtype;
  v_existing   public.points_ledger%rowtype;
  v_max        integer;
  v_hours      integer;
  v_from_plan  integer;
  v_from_extra integer;
  v_now        timestamptz := now();
begin
  if p_cost is null or p_cost <= 0 then
    raise exception 'Costo non valido: %', p_cost using errcode = '22023';
  end if;
  if p_request_id is null or length(p_request_id) = 0 or length(p_request_id) > 200 then
    raise exception 'request_id non valido' using errcode = '22023';
  end if;

  -- Lock della riga: le richieste parallele dello stesso utente si mettono in fila.
  select * into v_profile from public.users_profiles where id = p_user_id for update;
  if not found then
    return jsonb_build_object('ok', false, 'error', 'PROFILE_NOT_FOUND');
  end if;

  select points_per_window, window_hours into v_max, v_hours
  from public.plan_limits where plan = v_profile.plan;

  -- Richiesta già addebitata (retry): restituisce l'esito di allora.
  select * into v_existing from public.points_ledger where request_id = p_request_id;
  if found then
    if v_existing.user_id <> p_user_id or v_existing.kind <> 'charge' then
      raise exception 'request_id già usato' using errcode = '23505';
    end if;
    return jsonb_build_object(
      'ok',               true,
      'duplicate',        true,
      'plan',             v_profile.plan,
      'charged_plan',     v_existing.points_plan,
      'charged_extra',    v_existing.points_extra,
      'points_remaining', v_profile.points_remaining,
      'points_max',       v_max,
      'extra_points',     v_profile.extra_points,
      'window_reset_at',  v_profile.window_reset_at
    );
  end if;

  -- Piano insufficiente per il modello o la funzione richiesta.
  if v_profile.plan < p_min_plan then
    return jsonb_build_object(
      'ok',            false,
      'error',         'PLAN_REQUIRED',
      'plan',          v_profile.plan,
      'required_plan', p_min_plan
    );
  end if;

  -- Finestra di 5 ore scaduta: serbatoio di nuovo pieno, timer fermo.
  if v_profile.window_reset_at is not null and v_profile.window_reset_at <= v_now then
    v_profile.points_remaining := v_max;
    v_profile.window_reset_at  := null;
  end if;
  -- Dopo un downgrade i punti non possono superare il massimo del nuovo piano.
  v_profile.points_remaining := least(v_profile.points_remaining, v_max);

  if v_profile.points_remaining + v_profile.extra_points < p_cost then
    -- Salva comunque l'eventuale ricarica appena calcolata.
    update public.users_profiles
       set points_remaining = v_profile.points_remaining,
           window_reset_at  = v_profile.window_reset_at
     where id = p_user_id;

    return jsonb_build_object(
      'ok',               false,
      'error',            'INSUFFICIENT_POINTS',
      'plan',             v_profile.plan,
      'cost',             p_cost,
      'points_remaining', v_profile.points_remaining,
      'points_max',       v_max,
      'extra_points',     v_profile.extra_points,
      'window_reset_at',  v_profile.window_reset_at
    );
  end if;

  -- Prima i punti del piano, poi quelli extra.
  v_from_plan  := least(v_profile.points_remaining, p_cost);
  v_from_extra := p_cost - v_from_plan;

  -- Primo messaggio a serbatoio pieno: parte il timer delle 5 ore.
  if v_profile.window_reset_at is null then
    v_profile.window_reset_at := v_now + make_interval(hours => v_hours);
  end if;

  update public.users_profiles
     set points_remaining = v_profile.points_remaining - v_from_plan,
         extra_points     = v_profile.extra_points - v_from_extra,
         window_reset_at  = v_profile.window_reset_at
   where id = p_user_id;

  insert into public.points_ledger
    (user_id, request_id, kind, points_plan, points_extra, model, chat_id, window_reset_at, metadata)
  values
    (p_user_id, p_request_id, 'charge', v_from_plan, v_from_extra, p_model, p_chat_id,
     v_profile.window_reset_at, coalesce(p_metadata, '{}'::jsonb));

  return jsonb_build_object(
    'ok',               true,
    'duplicate',        false,
    'plan',             v_profile.plan,
    'charged_plan',     v_from_plan,
    'charged_extra',    v_from_extra,
    'points_remaining', v_profile.points_remaining - v_from_plan,
    'points_max',       v_max,
    'extra_points',     v_profile.extra_points - v_from_extra,
    'window_reset_at',  v_profile.window_reset_at
  );
end;
$$;


-- Rimborso di un addebito (es. OpenRouter ha fallito prima di rispondere).
-- I punti extra tornano sempre; quelli del piano solo se la finestra in cui
-- sono stati spesi è ancora quella attiva (altrimenti sono già stati ricaricati).
-- Un addebito si può rimborsare una volta sola.
create or replace function public.refund_points(
  p_request_id text,
  p_reason     text default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_charge  public.points_ledger%rowtype;
  v_profile public.users_profiles%rowtype;
  v_max     integer;
  v_plan_back integer := 0;
  v_rows    integer;
begin
  select * into v_charge
  from public.points_ledger
  where request_id = p_request_id and kind = 'charge';
  if not found then
    return jsonb_build_object('ok', false, 'error', 'CHARGE_NOT_FOUND');
  end if;

  select * into v_profile from public.users_profiles where id = v_charge.user_id for update;
  select points_per_window into v_max from public.plan_limits where plan = v_profile.plan;

  if v_profile.window_reset_at is not distinct from v_charge.window_reset_at
     and v_profile.window_reset_at > now() then
    v_plan_back := v_charge.points_plan;
  end if;

  insert into public.points_ledger
    (user_id, request_id, kind, points_plan, points_extra, model, chat_id, window_reset_at, metadata)
  values
    (v_charge.user_id, 'refund:' || p_request_id, 'refund', v_plan_back, v_charge.points_extra,
     v_charge.model, v_charge.chat_id, v_charge.window_reset_at,
     jsonb_build_object('reason', p_reason))
  on conflict (request_id) do nothing;

  get diagnostics v_rows = row_count;
  if v_rows = 0 then
    return jsonb_build_object('ok', false, 'error', 'ALREADY_REFUNDED');
  end if;

  update public.users_profiles
     set points_remaining = least(v_max, points_remaining + v_plan_back),
         extra_points     = extra_points + v_charge.points_extra
   where id = v_charge.user_id;

  return jsonb_build_object(
    'ok',            true,
    'refunded_plan', v_plan_back,
    'refunded_extra', v_charge.points_extra
  );
end;
$$;


-- Cambio piano (dal webhook Stripe).
--   Upgrade:   i punti rimasti salgono della differenza tra i due massimi
--              (chi passa da Plus a Pro a metà finestra riceve subito +800).
--   Downgrade: i punti rimasti vengono tagliati al massimo del nuovo piano.
--   p_ref:     id dell'evento Stripe, per non applicare due volte lo stesso cambio.
create or replace function public.set_user_plan(
  p_user_id                uuid,
  p_plan                   public.jack_plan,
  p_ref                    text,
  p_stripe_customer_id     text default null,
  p_stripe_subscription_id text default null,
  p_subscription_status    text default null,
  p_current_period_end     timestamptz default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_profile public.users_profiles%rowtype;
  v_old_max integer;
  v_new_max integer;
  v_points  integer;
  v_rows    integer;
begin
  select * into v_profile from public.users_profiles where id = p_user_id for update;
  if not found then
    return jsonb_build_object('ok', false, 'error', 'PROFILE_NOT_FOUND');
  end if;

  insert into public.points_ledger (user_id, request_id, kind, metadata)
  values (p_user_id, 'plan:' || p_ref, 'plan_change',
          jsonb_build_object('from', v_profile.plan, 'to', p_plan))
  on conflict (request_id) do nothing;
  get diagnostics v_rows = row_count;
  if v_rows = 0 then
    return jsonb_build_object('ok', true, 'duplicate', true, 'plan', v_profile.plan);
  end if;

  select points_per_window into v_old_max from public.plan_limits where plan = v_profile.plan;
  select points_per_window into v_new_max from public.plan_limits where plan = p_plan;

  v_points := v_profile.points_remaining;
  if v_profile.window_reset_at is not null and v_profile.window_reset_at <= now() then
    v_points := v_old_max;
    v_profile.window_reset_at := null;
  end if;

  if v_new_max > v_old_max then
    v_points := v_points + (v_new_max - v_old_max);
  end if;
  v_points := least(v_points, v_new_max);

  update public.users_profiles
     set plan                   = p_plan,
         points_remaining       = v_points,
         window_reset_at        = case when v_points >= v_new_max then null
                                       else v_profile.window_reset_at end,
         stripe_customer_id     = coalesce(p_stripe_customer_id, stripe_customer_id),
         stripe_subscription_id = coalesce(p_stripe_subscription_id, stripe_subscription_id),
         subscription_status    = coalesce(p_subscription_status, subscription_status),
         current_period_end     = coalesce(p_current_period_end, current_period_end)
   where id = p_user_id;

  return jsonb_build_object('ok', true, 'duplicate', false, 'plan', p_plan,
                            'points_remaining', v_points, 'points_max', v_new_max);
end;
$$;


-- Ricarica "Turbo": aggiunge punti extra. p_ref = id della sessione/pagamento
-- Stripe, così un webhook ripetuto non accredita due volte.
create or replace function public.add_extra_points(
  p_user_id uuid,
  p_points  integer,
  p_ref     text
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_rows  integer;
  v_extra integer;
begin
  if p_points is null or p_points <= 0 then
    raise exception 'Punti non validi: %', p_points using errcode = '22023';
  end if;

  perform 1 from public.users_profiles where id = p_user_id for update;
  if not found then
    return jsonb_build_object('ok', false, 'error', 'PROFILE_NOT_FOUND');
  end if;

  insert into public.points_ledger (user_id, request_id, kind, points_extra)
  values (p_user_id, 'topup:' || p_ref, 'topup', p_points)
  on conflict (request_id) do nothing;
  get diagnostics v_rows = row_count;
  if v_rows = 0 then
    return jsonb_build_object('ok', true, 'duplicate', true);
  end if;

  update public.users_profiles
     set extra_points = extra_points + p_points
   where id = p_user_id
  returning extra_points into v_extra;

  return jsonb_build_object('ok', true, 'duplicate', false, 'extra_points', v_extra);
end;
$$;


-- -----------------------------------------------------------------------------
-- 8. Permessi sulle funzioni
-- -----------------------------------------------------------------------------
-- Le funzioni che muovono punti o piani le chiama SOLO il server (service role).
revoke all on function public.consume_points(uuid, integer, text, public.jack_plan, text, uuid, jsonb) from public, anon, authenticated;
revoke all on function public.refund_points(text, text) from public, anon, authenticated;
revoke all on function public.set_user_plan(uuid, public.jack_plan, text, text, text, text, timestamptz) from public, anon, authenticated;
revoke all on function public.add_extra_points(uuid, integer, text) from public, anon, authenticated;
revoke all on function public.get_points_status(uuid) from public, anon, authenticated;
revoke all on function public.handle_new_user() from public, anon, authenticated;
revoke all on function public.chat_messages_before_insert() from public, anon, authenticated;

grant execute on function public.consume_points(uuid, integer, text, public.jack_plan, text, uuid, jsonb) to service_role;
grant execute on function public.refund_points(text, text) to service_role;
grant execute on function public.set_user_plan(uuid, public.jack_plan, text, text, text, text, timestamptz) to service_role;
grant execute on function public.add_extra_points(uuid, integer, text) to service_role;
grant execute on function public.get_points_status(uuid) to service_role;

-- Il browser può solo leggere i propri punti.
revoke all on function public.my_points_status() from public, anon;
grant execute on function public.my_points_status() to authenticated;


-- -----------------------------------------------------------------------------
-- 9. Row Level Security
-- -----------------------------------------------------------------------------
alter table public.plan_limits    enable row level security;
alter table public.users_profiles enable row level security;
alter table public.chats          enable row level security;
alter table public.chat_messages  enable row level security;
alter table public.points_ledger  enable row level security;
alter table public.stripe_events  enable row level security;   -- nessuna policy: solo service role

-- Limiti dei piani: pubblici (servono alla pagina prezzi).
drop policy if exists "plan_limits leggibili da tutti" on public.plan_limits;
create policy "plan_limits leggibili da tutti"
  on public.plan_limits for select
  to anon, authenticated
  using (true);

-- Profilo: solo lettura del proprio. Nessuna policy di UPDATE/INSERT/DELETE:
-- punti, piano e Stripe li cambia solo il server.
drop policy if exists "profilo: leggo il mio" on public.users_profiles;
create policy "profilo: leggo il mio"
  on public.users_profiles for select
  to authenticated
  using ((select auth.uid()) = id);

-- Chat: l'utente gestisce le proprie (crea, rinomina, archivia, cancella).
drop policy if exists "chat: leggo le mie" on public.chats;
create policy "chat: leggo le mie"
  on public.chats for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "chat: creo le mie" on public.chats;
create policy "chat: creo le mie"
  on public.chats for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "chat: modifico le mie" on public.chats;
create policy "chat: modifico le mie"
  on public.chats for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "chat: cancello le mie" on public.chats;
create policy "chat: cancello le mie"
  on public.chats for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- Messaggi: l'utente li legge e li cancella, ma li SCRIVE solo il server
-- (così nessuno può inventarsi risposte dell'assistente o punti addebitati).
drop policy if exists "messaggi: leggo i miei" on public.chat_messages;
create policy "messaggi: leggo i miei"
  on public.chat_messages for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "messaggi: cancello i miei" on public.chat_messages;
create policy "messaggi: cancello i miei"
  on public.chat_messages for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- Storico punti: solo lettura del proprio.
drop policy if exists "registro punti: leggo il mio" on public.points_ledger;
create policy "registro punti: leggo il mio"
  on public.points_ledger for select
  to authenticated
  using ((select auth.uid()) = user_id);
