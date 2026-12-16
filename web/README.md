# Jack Web (Next.js + Supabase + OpenRouter + Stripe)

Backend della versione web di Jack con piani in abbonamento e punti a finestra di 5 ore.

## Cosa c'è finora

| File | Cosa fa |
|---|---|
| `supabase/migrations/20261216000000_jack_piani_punti.sql` | Tabelle, trigger, funzioni dei punti e RLS |
| `lib/jack/plans.ts` | Piani, funzioni sbloccate, catalogo modelli OpenRouter |
| `lib/jack/points.ts` | `checkAndDeductPoints`, rimborso, stato dei punti, errori HTTP |
| `lib/supabase/admin.ts` | Client Supabase con service role (solo server) |

Prossimi passi: `/api/chat` (streaming OpenRouter) e `/api/webhooks/stripe`.

## Installazione

1. Progetto Next.js (App Router, TypeScript, alias `@/*`), poi:
   ```
   npm i @supabase/supabase-js @supabase/ssr server-only
   ```
2. Supabase: incolla il file SQL nell'SQL editor ed eseguilo. Usa un progetto
   nuovo oppure quello del Jack in Python: i messaggi stanno in `chat_messages`,
   quindi non toccano la tabella `messages` esistente.
3. Variabili d'ambiente (`.env.local`, mai nel repository):
   ```
   NEXT_PUBLIC_SUPABASE_URL=
   NEXT_PUBLIC_SUPABASE_ANON_KEY=
   SUPABASE_SERVICE_ROLE_KEY=
   OPENROUTER_API_KEY=
   STRIPE_SECRET_KEY=
   STRIPE_WEBHOOK_SECRET=
   ```

## Regole dei punti

- Punti base: veloce 1, intermedio 4, pesante 12 (o3-pro 40).
- Moltiplicatori: allegati/input pesanti x2 o x3; Ragionamento Profondo x2,
  multi-agente x2, Agente Autonomo x3. Si moltiplicano tra loro.
- Il timer di 5 ore parte al primo messaggio a serbatoio pieno; allo scadere i
  punti tornano al massimo del piano.
- Si scala prima dai punti del piano, poi dagli `extra_points` (Turbo Ricarica).
- Upgrade a metà finestra: i punti rimasti salgono della differenza tra i due
  piani. Downgrade: i punti vengono tagliati al massimo del nuovo piano.
