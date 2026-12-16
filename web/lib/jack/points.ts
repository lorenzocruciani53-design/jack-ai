import 'server-only';

import { randomUUID } from 'node:crypto';

import { supabaseAdmin } from '@/lib/supabase/admin';
import {
  AUTO_ROUTER_ID,
  type Feature,
  type ModelInfo,
  type PlanId,
  PLANS,
  canUseModel,
  effectiveContextTokens,
  getModel,
  higherPlan,
  isPlanId,
  minPlanForFeature,
  modelBasePoints,
  modelsForPlan,
  planHasFeature,
} from '@/lib/jack/plans';

/**
 * Jack · Controllo permessi e scalo dei punti.
 *
 * Uso tipico in una API route:
 *
 *   const userId = (await supabase.auth.getUser()).data.user?.id; // dalla sessione, MAI dal body
 *   const check = await checkAndDeductPoints({ userId, model, mode, attachments, inputChars });
 *   if (!check.ok) return pointsErrorResponse(check.error);
 *   try { ...chiamata a OpenRouter con check.model... }
 *   catch (e) { if (nessun token ricevuto) await refundPoints(check.requestId, 'openrouter_error'); }
 *
 * Il controllo avviene due volte: qui (per dare errori chiari prima di
 * toccare il database) e dentro `consume_points` in Postgres, sotto lock,
 * che è quello che conta davvero contro richieste parallele o manomesse.
 */

// -----------------------------------------------------------------------------
// Tipi
// -----------------------------------------------------------------------------

export type ChatMode = 'chat' | 'deep_reasoning' | 'multi_agent' | 'autonomous_agent';

export interface AttachmentInfo {
  kind: 'pdf' | 'image' | 'text' | 'other';
  sizeBytes: number;
  /** Pagine, se è un PDF e il server le ha contate. */
  pages?: number;
}

export interface PointsRequest {
  /** Id utente preso dalla sessione Supabase lato server. */
  userId: string | null | undefined;
  /** Id del modello OpenRouter, oppure `jack/auto` (solo Max). */
  model: string;
  mode?: ChatMode;
  attachments?: readonly AttachmentInfo[];
  /** Lunghezza in caratteri di ciò che si manda al modello (messaggio + storico + testo estratto). */
  inputChars?: number;
  useWebSearch?: boolean;
  useLongTermMemory?: boolean;
  chatId?: string | null;
  /** Chiave di idempotenza: se il client riprova, passa la stessa. Se manca se ne crea una. */
  requestId?: string;
}

export type PointsErrorCode =
  | 'UNAUTHENTICATED'
  | 'PROFILE_NOT_FOUND'
  | 'UNKNOWN_MODEL'
  | 'MODEL_NOT_ALLOWED'
  | 'FEATURE_NOT_ALLOWED'
  | 'MODEL_CAPABILITY'
  | 'INSUFFICIENT_POINTS'
  | 'COST_EXCEEDS_CAPACITY'
  | 'INTERNAL';

export interface PointsError {
  code: PointsErrorCode;
  /** Stato HTTP consigliato. */
  status: number;
  /** Messaggio in italiano, da mostrare così com'è all'utente. */
  message: string;
  plan?: PlanId;
  requiredPlan?: PlanId;
  feature?: Feature;
  cost?: number;
  pointsRemaining?: number;
  extraPoints?: number;
  pointsMax?: number;
  /** Quando i punti del piano tornano pieni (ISO). */
  resetAt?: string | null;
  retryAfterSeconds?: number;
  /** Max può comprare una Turbo Ricarica; gli altri possono fare upgrade. */
  canBuyTurbo?: boolean;
}

export interface PointsGranted {
  ok: true;
  requestId: string;
  /** Modello da chiamare davvero su OpenRouter (già risolto se era `jack/auto`). */
  model: string;
  modelInfo: ModelInfo;
  plan: PlanId;
  cost: number;
  multiplier: number;
  chargedFromPlan: number;
  chargedFromExtra: number;
  pointsRemaining: number;
  extraPoints: number;
  pointsMax: number;
  resetAt: string | null;
  /** Token di contesto utilizzabili con questo piano e modello. */
  contextTokens: number;
  maxOutputTokens: number;
  /** true se era un retry della stessa richiesta: i punti non sono stati riscalati. */
  duplicate: boolean;
}

export type PointsResult = PointsGranted | { ok: false; error: PointsError };

// -----------------------------------------------------------------------------
// Calcolo del costo
// -----------------------------------------------------------------------------

const MB = 1024 * 1024;

/** Soglie oltre le quali un allegato o un input conta come "pesante". */
export const HEAVY_INPUT = {
  x2: { pdfPages: 20, fileBytes: 5 * MB, totalBytes: 10 * MB, inputChars: 60_000 },
  x3: { pdfPages: 100, fileBytes: 20 * MB, totalBytes: 40 * MB, inputChars: 200_000 },
} as const;

export const MODE_MULTIPLIER: Record<ChatMode, number> = {
  chat: 1,
  deep_reasoning: 2, // più token di ragionamento
  multi_agent: 2, // 3 agenti in fila: ricerca, analisi, risposta
  autonomous_agent: 3, // catena di molte chiamate
};

const MODE_FEATURE: Record<ChatMode, Feature> = {
  chat: 'chat',
  deep_reasoning: 'deep_reasoning',
  multi_agent: 'multi_agent',
  autonomous_agent: 'autonomous_agent',
};

export function inputMultiplier(attachments: readonly AttachmentInfo[] = [], inputChars = 0): number {
  const totalBytes = attachments.reduce((sum, a) => sum + Math.max(0, a.sizeBytes), 0);
  const exceeds = (t: (typeof HEAVY_INPUT)['x2' | 'x3']) =>
    inputChars > t.inputChars ||
    totalBytes > t.totalBytes ||
    attachments.some((a) => a.sizeBytes > t.fileBytes || (a.kind === 'pdf' && (a.pages ?? 0) > t.pdfPages));

  if (exceeds(HEAVY_INPUT.x3)) return 3;
  if (exceeds(HEAVY_INPUT.x2)) return 2;
  return 1;
}

export function computeCost(
  model: ModelInfo,
  opts: { mode?: ChatMode; attachments?: readonly AttachmentInfo[]; inputChars?: number },
): { cost: number; multiplier: number; basePoints: number } {
  const basePoints = modelBasePoints(model);
  const multiplier = inputMultiplier(opts.attachments, opts.inputChars) * MODE_MULTIPLIER[opts.mode ?? 'chat'];
  return { cost: Math.ceil(basePoints * multiplier), multiplier, basePoints };
}

// -----------------------------------------------------------------------------
// Auto-Router (Max)
// -----------------------------------------------------------------------------

/** Preferenze in ordine: il primo modello consentito e adatto vince. */
const AUTO_PREFERENCES = {
  reasoning: ['anthropic/claude-opus-4', 'openai/o3', 'google/gemini-2.5-pro'],
  longContext: ['google/gemini-2.5-pro', 'google/gemini-2.0-flash-001'],
  general: ['anthropic/claude-3.5-sonnet', 'openai/gpt-4o', 'google/gemini-2.0-flash-001'],
} as const;

export function chooseAutoModel(
  plan: PlanId,
  opts: { mode?: ChatMode; attachments?: readonly AttachmentInfo[]; inputChars?: number },
): ModelInfo {
  const allowed = new Map(modelsForPlan(plan).map((m) => [m.id, m]));
  const needsVision = (opts.attachments ?? []).some((a) => a.kind === 'image');
  const approxTokens = Math.ceil((opts.inputChars ?? 0) / 3.5);

  let order: readonly string[];
  if (approxTokens > 150_000) order = AUTO_PREFERENCES.longContext;
  else if (opts.mode && opts.mode !== 'chat') order = AUTO_PREFERENCES.reasoning;
  else order = AUTO_PREFERENCES.general;

  const fits = (m: ModelInfo) => (!needsVision || m.vision) && m.contextTokens >= approxTokens;
  for (const id of order) {
    const m = allowed.get(id);
    if (m && fits(m)) return m;
  }
  const fallback = [...allowed.values()].find(fits);
  if (!fallback) throw new Error('Nessun modello adatto per l\'Auto-Router');
  return fallback;
}

// -----------------------------------------------------------------------------
// Funzione principale
// -----------------------------------------------------------------------------

interface ConsumeRow {
  ok: boolean;
  error?: 'PROFILE_NOT_FOUND' | 'PLAN_REQUIRED' | 'INSUFFICIENT_POINTS';
  duplicate?: boolean;
  plan?: string;
  required_plan?: string;
  cost?: number;
  charged_plan?: number;
  charged_extra?: number;
  points_remaining?: number;
  points_max?: number;
  extra_points?: number;
  window_reset_at?: string | null;
}

export async function checkAndDeductPoints(req: PointsRequest): Promise<PointsResult> {
  if (!req.userId) {
    return fail({ code: 'UNAUTHENTICATED', status: 401, message: 'Accedi per usare Jack.' });
  }

  const db = supabaseAdmin();
  const mode: ChatMode = req.mode ?? 'chat';
  const attachments = req.attachments ?? [];

  // 1. Piano dell'utente.
  const { data: profile, error: profileError } = await db
    .from('users_profiles')
    .select('plan')
    .eq('id', req.userId)
    .maybeSingle();

  if (profileError) {
    console.error('[punti] lettura profilo', profileError);
    return internalError();
  }
  if (!profile || !isPlanId(profile.plan)) {
    return fail({ code: 'PROFILE_NOT_FOUND', status: 404, message: 'Profilo non trovato. Esci e rientra.' });
  }
  const plan: PlanId = profile.plan;

  // 2. Funzioni richieste: ognuna ha un piano minimo.
  const features: Feature[] = [MODE_FEATURE[mode]];
  if (attachments.length > 0) features.push('file_analysis');
  if (req.useWebSearch) features.push('web_search');
  if (req.useLongTermMemory) features.push('long_term_memory');
  if (req.model === AUTO_ROUTER_ID) features.push('auto_router');

  for (const feature of features) {
    if (!planHasFeature(plan, feature)) {
      const requiredPlan = minPlanForFeature(feature);
      return fail({
        code: 'FEATURE_NOT_ALLOWED',
        status: 403,
        message: `${FEATURE_LABEL[feature]} è disponibile dal piano ${PLANS[requiredPlan].label}.`,
        plan,
        requiredPlan,
        feature,
      });
    }
  }

  // 3. Modello: esiste ed è incluso nel piano?
  let modelInfo: ModelInfo | undefined;
  if (req.model === AUTO_ROUTER_ID) {
    modelInfo = chooseAutoModel(plan, { mode, attachments, inputChars: req.inputChars });
  } else {
    modelInfo = getModel(req.model);
    if (!modelInfo) {
      return fail({ code: 'UNKNOWN_MODEL', status: 400, message: 'Modello non disponibile in Jack.' });
    }
    if (!canUseModel(plan, modelInfo)) {
      return fail({
        code: 'MODEL_NOT_ALLOWED',
        status: 403,
        message: `${modelInfo.label} è disponibile dal piano ${PLANS[modelInfo.minPlan].label}. Il tuo piano è ${PLANS[plan].label}.`,
        plan,
        requiredPlan: modelInfo.minPlan,
      });
    }
  }

  if (attachments.some((a) => a.kind === 'image') && !modelInfo.vision) {
    return fail({
      code: 'MODEL_CAPABILITY',
      status: 400,
      message: `${modelInfo.label} non legge le immagini: scegli un altro modello.`,
      plan,
    });
  }

  // 4. Costo in punti.
  const { cost, multiplier } = computeCost(modelInfo, { mode, attachments, inputChars: req.inputChars });

  // Piano minimo complessivo, ricontrollato in Postgres sotto lock.
  const minPlan = features.map(minPlanForFeature).reduce(higherPlan, modelInfo.minPlan);

  // 5. Scalo atomico.
  const requestId = req.requestId ?? randomUUID();
  const { data, error } = await db.rpc('consume_points', {
    p_user_id: req.userId,
    p_cost: cost,
    p_request_id: requestId,
    p_min_plan: minPlan,
    p_model: modelInfo.id,
    p_chat_id: req.chatId ?? null,
    p_metadata: { mode, multiplier, requested_model: req.model, attachments: attachments.length },
  });

  if (error) {
    console.error('[punti] consume_points', error);
    return internalError();
  }

  const row = data as ConsumeRow;

  if (!row.ok) {
    if (row.error === 'PROFILE_NOT_FOUND') {
      return fail({ code: 'PROFILE_NOT_FOUND', status: 404, message: 'Profilo non trovato. Esci e rientra.' });
    }
    if (row.error === 'PLAN_REQUIRED') {
      // Il piano è cambiato tra il controllo e lo scalo (es. abbonamento appena scaduto).
      const requiredPlan = isPlanId(row.required_plan) ? row.required_plan : minPlan;
      return fail({
        code: 'MODEL_NOT_ALLOWED',
        status: 403,
        message: `Serve il piano ${PLANS[requiredPlan].label} per questa richiesta.`,
        plan: isPlanId(row.plan) ? row.plan : plan,
        requiredPlan,
      });
    }
    return insufficientPoints(plan, cost, row);
  }

  return {
    ok: true,
    requestId,
    model: modelInfo.id,
    modelInfo,
    plan,
    cost,
    multiplier,
    chargedFromPlan: row.charged_plan ?? 0,
    chargedFromExtra: row.charged_extra ?? 0,
    pointsRemaining: row.points_remaining ?? 0,
    extraPoints: row.extra_points ?? 0,
    pointsMax: row.points_max ?? PLANS[plan].pointsPerWindow,
    resetAt: row.window_reset_at ?? null,
    contextTokens: effectiveContextTokens(plan, modelInfo),
    maxOutputTokens: PLANS[plan].maxOutputTokens,
    duplicate: row.duplicate ?? false,
  };
}

// -----------------------------------------------------------------------------
// Rimborso e stato
// -----------------------------------------------------------------------------

/**
 * Restituisce i punti di una richiesta fallita PRIMA che il modello abbia
 * prodotto qualcosa (errore OpenRouter, timeout di connessione...). Se la
 * risposta è arrivata anche solo in parte, i punti restano scalati.
 */
export async function refundPoints(requestId: string, reason: string): Promise<boolean> {
  const { data, error } = await supabaseAdmin().rpc('refund_points', {
    p_request_id: requestId,
    p_reason: reason,
  });
  if (error) {
    console.error('[punti] refund_points', error);
    return false;
  }
  return Boolean((data as { ok?: boolean } | null)?.ok);
}

export interface PointsStatus {
  plan: PlanId;
  pointsRemaining: number;
  pointsMax: number;
  extraPoints: number;
  resetAt: string | null;
  resetInSeconds: number | null;
}

/** Stato dei punti per l'interfaccia (barra del serbatoio, conto alla rovescia). */
export async function getPointsStatus(userId: string): Promise<PointsStatus | null> {
  const { data, error } = await supabaseAdmin().rpc('get_points_status', { p_user_id: userId });
  if (error) {
    console.error('[punti] get_points_status', error);
    return null;
  }
  const row = data as {
    plan: string;
    points_remaining: number;
    points_max: number;
    extra_points: number;
    window_reset_at: string | null;
  } | null;
  if (!row || !isPlanId(row.plan)) return null;
  return {
    plan: row.plan,
    pointsRemaining: row.points_remaining,
    pointsMax: row.points_max,
    extraPoints: row.extra_points,
    resetAt: row.window_reset_at,
    resetInSeconds: secondsUntil(row.window_reset_at),
  };
}

// -----------------------------------------------------------------------------
// Risposta HTTP per gli errori
// -----------------------------------------------------------------------------

export function pointsErrorResponse(error: PointsError): Response {
  const headers = new Headers({ 'Content-Type': 'application/json; charset=utf-8' });
  if (error.retryAfterSeconds != null) headers.set('Retry-After', String(error.retryAfterSeconds));
  return new Response(JSON.stringify({ error }), { status: error.status, headers });
}

// -----------------------------------------------------------------------------
// Utilità interne
// -----------------------------------------------------------------------------

const FEATURE_LABEL: Record<Feature, string> = {
  chat: 'La chat',
  long_term_memory: 'La memoria a lungo termine',
  file_analysis: 'La lettura di PDF e immagini',
  web_search: 'La ricerca sul web',
  deep_reasoning: 'Il Ragionamento Profondo',
  multi_agent: 'La modalità multi-agente',
  auto_router: "L'Auto-Router",
  max_context: 'La finestra di contesto massima',
  autonomous_agent: "L'Agente Autonomo",
  turbo_topup: 'La Turbo Ricarica',
};

function fail(error: PointsError): { ok: false; error: PointsError } {
  return { ok: false, error };
}

function internalError(): { ok: false; error: PointsError } {
  return fail({ code: 'INTERNAL', status: 500, message: 'Errore temporaneo. Riprova tra qualche secondo.' });
}

function secondsUntil(iso: string | null | undefined): number | null {
  if (!iso) return null;
  return Math.max(0, Math.ceil((new Date(iso).getTime() - Date.now()) / 1000));
}

/** "2 h 14 min", "45 min", "meno di un minuto". */
export function formatWait(seconds: number): string {
  if (seconds < 60) return 'meno di un minuto';
  const totalMin = Math.ceil(seconds / 60);
  const h = Math.floor(totalMin / 60);
  const m = totalMin % 60;
  if (h === 0) return `${m} min`;
  return m === 0 ? `${h} h` : `${h} h ${m} min`;
}

function insufficientPoints(plan: PlanId, cost: number, row: ConsumeRow): { ok: false; error: PointsError } {
  const remaining = row.points_remaining ?? 0;
  const extra = row.extra_points ?? 0;
  const max = row.points_max ?? PLANS[plan].pointsPerWindow;
  const resetAt = row.window_reset_at ?? null;
  const wait = secondsUntil(resetAt);
  const canBuyTurbo = planHasFeature(plan, 'turbo_topup');

  // La richiesta costa più di quanto il serbatoio possa mai contenere:
  // aspettare il reset non servirebbe.
  if (wait === null || cost > max + extra) {
    return fail({
      code: 'COST_EXCEEDS_CAPACITY',
      status: 402,
      message: `Questa richiesta costa ${cost} punti, più di quanti ne hai a disposizione (${remaining + extra}). Riduci gli allegati, cambia modello o passa a un piano superiore.`,
      plan,
      cost,
      pointsRemaining: remaining,
      extraPoints: extra,
      pointsMax: max,
      resetAt: null,
      canBuyTurbo,
    });
  }

  const suggestion = canBuyTurbo
    ? ' Puoi continuare subito con una Turbo Ricarica.'
    : ' Passa a un piano superiore per avere più punti.';

  return fail({
    code: 'INSUFFICIENT_POINTS',
    status: 429,
    message: `Punti esauriti: questa richiesta ne costa ${cost} e te ne restano ${remaining + extra}. Il serbatoio torna pieno (${max} punti) tra ${formatWait(wait)}.${suggestion}`,
    plan,
    cost,
    pointsRemaining: remaining,
    extraPoints: extra,
    pointsMax: max,
    resetAt,
    retryAfterSeconds: wait,
    canBuyTurbo,
  });
}
