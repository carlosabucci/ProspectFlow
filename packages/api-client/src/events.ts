import type { paths } from './generated.ts';

type EventPath = {
  [Path in keyof paths]: paths[Path] extends {
    get: { responses: { 200: { content: { 'text/event-stream': string } } } };
  }
    ? Path
    : never;
}[keyof paths];

export function subscribeEvents(path: EventPath, onMessage: (message: unknown) => void) {
  const stream = new EventSource(path);
  stream.onmessage = ({ data }) => {
    let message: unknown;
    try {
      message = JSON.parse(data);
    } catch {
      return;
    }
    onMessage(message);
  };
  // Native reconnection leaves the application's last confirmed state intact.
  return () => stream.close();
}
