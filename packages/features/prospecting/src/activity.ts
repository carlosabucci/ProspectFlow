import type { components } from '@prospectflow/api-client';

type Stats = components['schemas']['ProspectingStats'];
const metrics = ['total', 'wpp', 'cnpj', 'email', 'insta', 'sem_site', 'social', 'site'] as const;
export type Metric = (typeof metrics)[number];
export type Progress = { label: string; percent: number; current: number; total: number };
export type Activity = {
  level: 'info' | 'success' | 'warn' | 'error';
  message: string;
  time?: string;
};
export type Snapshot = {
  running: boolean;
  interrupted?: boolean;
  values?: Stats;
  baseline?: Stats;
  history: Partial<Record<Metric, number[]>>;
  progress?: Progress;
  activity?: Activity;
};
export const emptySnapshot: Snapshot = { running: false, history: {} };

function asObject(input: unknown): Record<string, unknown> | undefined {
  return input !== null && typeof input === 'object' && !Array.isArray(input)
    ? (input as Record<string, unknown>)
    : undefined;
}

function parseStats(input: unknown): Stats | undefined {
  const object = asObject(input);
  if (!object) return undefined;
  const values: Stats = {
    total: 0,
    wpp: 0,
    cnpj: 0,
    email: 0,
    insta: 0,
    sem_site: 0,
    social: 0,
    site: 0,
  };
  for (const field of metrics) {
    const value = object[field];
    if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) return undefined;
    values[field] = value;
  }
  return values;
}

function parseProgress(input: unknown): Progress | undefined {
  const value = asObject(input);
  if (typeof value?.label !== 'string' || value.label === '') return undefined;
  const count = (field: unknown) =>
    typeof field === 'number' && Number.isFinite(field) && field >= 0 ? field : 0;
  return {
    label: value.label,
    percent: Math.min(100, count(value.percent)),
    current: count(value.current),
    total: count(value.total),
  };
}

function applyStats(snapshot: Snapshot, input: unknown, initial = false): Snapshot {
  const values = parseStats(input);
  if (!values) return snapshot;
  const baseline = snapshot.baseline;
  const reset = initial || !baseline || metrics.some((metric) => values[metric] < baseline[metric]);
  const history = reset ? {} : { ...snapshot.history };
  for (const metric of metrics) {
    const samples = history[metric] ?? [];
    if (samples.at(-1) !== values[metric])
      history[metric] = [...samples, values[metric]].slice(-24);
  }
  return { ...snapshot, values, baseline: reset ? values : baseline, history };
}

export function applyActivity(snapshot: Snapshot, activity: Activity): Snapshot {
  if (
    activity.level === 'info' &&
    (snapshot.activity?.level === 'warn' || snapshot.activity?.level === 'error')
  )
    return snapshot;
  return { ...snapshot, activity };
}

export function readEvent(snapshot: Snapshot, input: unknown): Snapshot {
  const event = asObject(input);
  if (!event) return snapshot;
  switch (event.type) {
    case 'init':
      return applyStats(
        {
          ...snapshot,
          running: typeof event.running === 'boolean' ? event.running : snapshot.running,
          interrupted: event.interrupted === true,
          progress: parseProgress(event.progress),
          activity: undefined,
        },
        event.stats,
        true,
      );
    case 'stats':
      return applyStats(snapshot, event.data);
    case 'running':
      return typeof event.data === 'boolean'
        ? {
            ...snapshot,
            running: event.data,
            interrupted: event.data ? false : event.interrupted === true || snapshot.interrupted,
            progress: event.data ? snapshot.progress : undefined,
          }
        : snapshot;
    case 'progress':
      return { ...snapshot, progress: parseProgress(event.data) };
    case 'log': {
      const level = event.level;
      if (level !== 'info' && level !== 'success' && level !== 'warn' && level !== 'error')
        return snapshot;
      if (typeof event.msg !== 'string' || !event.msg.trim()) return snapshot;
      return applyActivity(snapshot, {
        level,
        message: event.msg,
        time: typeof event.ts === 'string' ? event.ts : undefined,
      });
    }
    default:
      return snapshot;
  }
}

export function series(samples: readonly number[]) {
  if (samples.length < 2) return undefined;
  const min = Math.min(...samples);
  const range = Math.max(...samples) - min;
  if (!range) return undefined;
  const points = samples.map(
    (value, index) =>
      `${(2 + (index / (samples.length - 1)) * 316).toFixed(2)} ${(62 - ((value - min) / range) * 60).toFixed(2)}`,
  );
  const line = `M${points.join(' L')}`;
  return { line, area: `${line} L318 64 L2 64 Z` };
}
