import createClient from 'openapi-fetch';
import type { paths } from './generated.ts';

export const api = createClient<paths>({ baseUrl: '' });
export type { components, operations, paths } from './generated.ts';
export { subscribeEvents } from './events.ts';
export { emptyJob, readJobEvent } from './job-events.ts';
export type { JobActivity, JobState } from './job-events.ts';
