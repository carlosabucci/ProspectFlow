import type { components } from './generated.ts';

export type JobActivity = components['schemas']['LogEntry'];
export type JobState<Key extends string> = {
  running: boolean;
  interrupted?: boolean;
  counts: Partial<Record<Key, number>>;
  activity: JobActivity[];
};

export function emptyJob<Key extends string>(): JobState<Key> {
  return { running: false, counts: {}, activity: [] };
}

function asObject(value: unknown): Record<string, unknown> | undefined {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : undefined;
}

export function readJobEvent<Key extends string>(
  state: JobState<Key>,
  input: unknown,
  keys: readonly Key[],
  capacity: number,
): JobState<Key> {
  const event = asObject(input);
  if (!event) return state;
  if (event.type === 'init' || event.type === 'stats') {
    const stats = asObject(event.type === 'init' ? event.stats : event.data);
    const counts: Partial<Record<Key, number>> = event.type === 'init' ? {} : { ...state.counts };
    if (stats)
      for (const key of keys) {
        const value = stats[key];
        if (typeof value === 'number' && Number.isSafeInteger(value) && value >= 0)
          counts[key] = value;
      }
    return {
      ...state,
      counts,
      activity: event.type === 'init' ? [] : state.activity,
      interrupted: event.type === 'init' ? event.interrupted === true : state.interrupted,
      running:
        event.type === 'init' && typeof event.running === 'boolean' ? event.running : state.running,
    };
  }
  if (event.type === 'running' && typeof event.data === 'boolean')
    return {
      ...state,
      running: event.data,
      interrupted: event.data ? false : event.interrupted === true || state.interrupted,
    };
  if (event.type === 'log' && typeof event.msg === 'string' && typeof event.ts === 'string') {
    const { ts, msg } = event;
    const level =
      event.level === 'warn' || event.level === 'error' || event.level === 'success'
        ? event.level
        : 'info';
    return { ...state, activity: [...state.activity, { ts, msg, level }].slice(-capacity) };
  }
  return state;
}
