/**
 * Jack · Piani, funzioni e catalogo modelli.
 *
 * Questo è l'unico posto dove si decide:
 *   - quanti punti ha ogni piano ogni 5 ore (gli stessi numeri sono nella
 *     tabella `plan_limits` di Supabase, che è quella usata davvero per
 *     scalare: se ne cambi uno, cambia anche l'altro);
 *   - quali funzioni sblocca ogni piano;
 *   - quali modelli OpenRouter esistono in Jack, quanto costano in punti e da
 *     quale piano in su si possono usare.
 *
 * Gli id dei modelli sono quelli di OpenRouter (https://openrouter.ai/models):
 * OpenRouter ritira e rinomina modelli spesso, quindi controlla che gli id qui
 * sotto siano ancora attivi prima di andare in produzione.
 */

// -----------------------------------------------------------------------------
// Piani
// -----------------------------------------------------------------------------

export const PLAN_IDS = ['free', 'plus', 'pro', 'max'] as const;
export type PlanId = (typeof PLAN_IDS)[number];

/** Ordine dei piani: un piano include tutto ciò che hanno quelli sotto. */
export const PLAN_RANK: Record<PlanId, number> = { free: 0, plus: 1, pro: 2, max: 3 };

export function isPlanId(value: unknown): value is PlanId {
  return typeof value === 'string' && (PLAN_IDS as readonly string[]).includes(value);
}

export function planAtLeast(plan: PlanId, required: PlanId): boolean {
  return PLAN_RANK[plan] >= PLAN_RANK[required];
}

export function higherPlan(a: PlanId, b: PlanId): PlanId {
  return PLAN_RANK[a] >= PLAN_RANK[b] ? a : b;
}

export type Feature =
  | 'chat'
  | 'long_term_memory'
  | 'file_analysis' // PDF, immagini e altri allegati
  | 'web_search'
  | 'deep_reasoning'
  | 'multi_agent' // ricerca + analisi + risposta
  | 'auto_router'
  | 'max_context'
  | 'autonomous_agent' // catene multi-step che producono report, codice, file
  | 'turbo_topup' // acquisto di punti extra
  | 'jack_code'; // Jack Code: scrive, apre e prova codice e progetti (dal piano Plus in su)

export interface PlanConfig {
  id: PlanId;
  label: string;
  /** Prezzo mensile IVA esclusa, solo per l'interfaccia (Stripe ha il suo). */
  priceEurMonthly: number;
  pointsPerWindow: number;
  windowHours: number;
  features: readonly Feature[];
  /** Tetto al contesto inviato al modello (token). Max usa quello pieno del modello. */
  maxContextTokens: number;
  /** Tetto ai token di risposta per singola chiamata. */
  maxOutputTokens: number;
}

const FREE_FEATURES = ['chat'] as const satisfies readonly Feature[];
const PLUS_FEATURES = [...FREE_FEATURES, 'long_term_memory', 'file_analysis', 'web_search', 'jack_code'] as const;
const PRO_FEATURES = [...PLUS_FEATURES, 'deep_reasoning', 'multi_agent'] as const;
const MAX_FEATURES = [...PRO_FEATURES, 'auto_router', 'max_context', 'autonomous_agent', 'turbo_topup'] as const;

export const PLANS: Record<PlanId, PlanConfig> = {
  free: {
    id: 'free',
    label: 'Free',
    priceEurMonthly: 0,
    pointsPerWindow: 30,
    windowHours: 5,
    features: FREE_FEATURES,
    maxContextTokens: 16_000,
    maxOutputTokens: 2_048,
  },
  plus: {
    id: 'plus',
    label: 'Plus',
    priceEurMonthly: 20,
    pointsPerWindow: 200,
    windowHours: 5,
    features: PLUS_FEATURES,
    maxContextTokens: 64_000,
    maxOutputTokens: 4_096,
  },
  pro: {
    id: 'pro',
    label: 'Pro',
    priceEurMonthly: 100,
    pointsPerWindow: 1_000,
    windowHours: 5,
    features: PRO_FEATURES,
    maxContextTokens: 128_000,
    maxOutputTokens: 8_192,
  },
  max: {
    id: 'max',
    label: 'Max',
    priceEurMonthly: 200,
    pointsPerWindow: 3_000,
    windowHours: 5,
    features: MAX_FEATURES,
    maxContextTokens: Number.POSITIVE_INFINITY,
    maxOutputTokens: 32_000,
  },
};

export function planHasFeature(plan: PlanId, feature: Feature): boolean {
  return PLANS[plan].features.includes(feature);
}

/** Il piano più basso che include una funzione. */
export function minPlanForFeature(feature: Feature): PlanId {
  const plan = PLAN_IDS.find((p) => planHasFeature(p, feature));
  if (!plan) throw new Error(`Funzione senza piano: ${feature}`);
  return plan;
}

// -----------------------------------------------------------------------------
// Modelli
// -----------------------------------------------------------------------------

/** Fascia di costo: decide i punti base per messaggio. */
export type ModelTier = 'fast' | 'intermediate' | 'heavy';

export const TIER_BASE_POINTS: Record<ModelTier, number> = {
  fast: 1, // Llama, Gemini Flash
  intermediate: 4, // Sonnet, GPT-4o
  heavy: 12, // Opus, modelli di ragionamento
};

export interface ModelInfo {
  id: string;
  label: string;
  tier: ModelTier;
  /** Piano minimo per usarlo. */
  minPlan: PlanId;
  /** Finestra di contesto del modello (token). */
  contextTokens: number;
  /** Accetta immagini in input. */
  vision: boolean;
  /** Modello di ragionamento (pensa prima di rispondere). */
  reasoning: boolean;
  /**
   * Punti base diversi da quelli della fascia, per i modelli che costano molto
   * più della media della loro fascia su OpenRouter.
   */
  basePointsOverride?: number;
}

/** Id "virtuale": Jack sceglie da solo il modello migliore (solo Max). */
export const AUTO_ROUTER_ID = 'jack/auto';

const MODEL_LIST: readonly ModelInfo[] = [
  // --- Free -----------------------------------------------------------------
  {
    id: 'meta-llama/llama-3.3-70b-instruct',
    label: 'Llama 3.3 70B',
    tier: 'fast',
    minPlan: 'free',
    contextTokens: 131_072,
    vision: false,
    reasoning: false,
  },
  {
    id: 'google/gemini-2.0-flash-001',
    label: 'Gemini 2.0 Flash',
    tier: 'fast',
    minPlan: 'free',
    contextTokens: 1_048_576,
    vision: true,
    reasoning: false,
  },
  // --- Plus -----------------------------------------------------------------
  {
    id: 'anthropic/claude-3.5-sonnet',
    label: 'Claude 3.5 Sonnet',
    tier: 'intermediate',
    minPlan: 'plus',
    contextTokens: 200_000,
    vision: true,
    reasoning: false,
  },
  {
    id: 'openai/gpt-4o',
    label: 'GPT-4o',
    tier: 'intermediate',
    minPlan: 'plus',
    contextTokens: 128_000,
    vision: true,
    reasoning: false,
  },
  // --- Pro ------------------------------------------------------------------
  {
    id: 'anthropic/claude-opus-4',
    label: 'Claude Opus',
    tier: 'heavy',
    minPlan: 'pro',
    contextTokens: 200_000,
    vision: true,
    reasoning: true,
  },
  {
    id: 'openai/o3',
    label: 'OpenAI o3',
    tier: 'heavy',
    minPlan: 'pro',
    contextTokens: 200_000,
    vision: true,
    reasoning: true,
  },
  {
    id: 'google/gemini-2.5-pro',
    label: 'Gemini 2.5 Pro',
    tier: 'heavy',
    minPlan: 'pro',
    contextTokens: 1_048_576,
    vision: true,
    reasoning: true,
  },
  // --- Max (modelli speciali) -------------------------------------------------
  {
    id: 'openai/o3-pro',
    label: 'OpenAI o3-pro',
    tier: 'heavy',
    minPlan: 'max',
    contextTokens: 200_000,
    vision: true,
    reasoning: true,
    // Su OpenRouter costa molte volte o3: 12 punti non coprirebbero il costo.
    basePointsOverride: 40,
  },
];

export const MODELS: ReadonlyMap<string, ModelInfo> = new Map(MODEL_LIST.map((m) => [m.id, m]));

export function getModel(id: string): ModelInfo | undefined {
  return MODELS.get(id);
}

export function modelBasePoints(model: ModelInfo): number {
  return model.basePointsOverride ?? TIER_BASE_POINTS[model.tier];
}

export function canUseModel(plan: PlanId, model: ModelInfo): boolean {
  return planAtLeast(plan, model.minPlan);
}

/** Modelli che un piano può scegliere, per il selettore nell'interfaccia. */
export function modelsForPlan(plan: PlanId): ModelInfo[] {
  return MODEL_LIST.filter((m) => canUseModel(plan, m));
}

/** Contesto massimo effettivo: il più piccolo tra limite del piano e del modello. */
export function effectiveContextTokens(plan: PlanId, model: ModelInfo): number {
  return Math.min(PLANS[plan].maxContextTokens, model.contextTokens);
}
