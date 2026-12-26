import { useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, ReactNode } from 'react';

export type DraggableWidget = { id: string; label: string; content: ReactNode };

type Props = {
  label: string;
  handleLabel: (label: string) => string;
  announcement: (label: string, position: number, total: number) => string;
  items: readonly DraggableWidget[];
  onReorder: (ids: string[]) => void;
};

const offsets: Record<string, number> = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 };

export function DraggableWidgetGrid({ label, handleLabel, announcement, items, onReorder }: Props) {
  const root = useRef<HTMLDivElement>(null);
  const active = useRef<{ id: string; pointerId: number; x: number; y: number } | undefined>(
    undefined,
  );
  const [target, setTarget] = useState<string>();
  const [grabbed, setGrabbed] = useState<string>();
  const [spoken, setSpoken] = useState('');

  function move(id: string, to: number) {
    const from = items.findIndex((widget) => widget.id === id);
    if (from < 0 || to < 0 || to >= items.length || from === to) return;
    const order = items.map((widget) => widget.id);
    order.splice(from, 1);
    order.splice(to, 0, id);
    const widget = items[from];
    if (!widget) return;
    onReorder(order);
    setSpoken(announcement(widget.label, to + 1, order.length));
  }

  function hit(x: number, y: number) {
    const card = root.current?.ownerDocument
      .elementFromPoint(x, y)
      ?.closest<HTMLElement>('[data-widget-id]');
    return card && root.current?.contains(card) ? card.dataset.widgetId : undefined;
  }

  function begin(event: PointerEvent<HTMLButtonElement>, id: string) {
    if (!event.isPrimary || event.button !== 0) return;
    active.current = { id, pointerId: event.pointerId, x: event.clientX, y: event.clientY };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function track(event: PointerEvent<HTMLButtonElement>) {
    const drag = active.current;
    if (!drag || drag.pointerId !== event.pointerId) return;
    if (!grabbed && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 6) return;
    setGrabbed(drag.id);
    setTarget(hit(event.clientX, event.clientY));
  }

  function clear() {
    active.current = undefined;
    setGrabbed(undefined);
    setTarget(undefined);
  }

  function finish(event: PointerEvent<HTMLButtonElement>) {
    const drag = active.current;
    if (!drag || drag.pointerId !== event.pointerId) return;
    const destination =
      Math.hypot(event.clientX - drag.x, event.clientY - drag.y) >= 6
        ? hit(event.clientX, event.clientY)
        : undefined;
    if (destination && destination !== drag.id)
      move(
        drag.id,
        items.findIndex((widget) => widget.id === destination),
      );
    clear();
  }

  function keyboard(event: KeyboardEvent<HTMLButtonElement>, id: string) {
    const offset = offsets[event.key];
    if (!event.altKey || offset === undefined) return;
    event.preventDefault();
    move(id, items.findIndex((widget) => widget.id === id) + offset);
  }

  return (
    <div className="widget-grid" role="group" aria-label={label} ref={root}>
      {items.map(({ id, label: name, content }) => (
        <div
          className="widget-grid-item"
          key={id}
          data-widget-id={id}
          data-grabbed={grabbed === id || undefined}
          data-drop={(target === id && grabbed !== id) || undefined}
        >
          {content}
          <button
            type="button"
            className="widget-grid-handle"
            aria-label={handleLabel(name)}
            title={handleLabel(name)}
            aria-keyshortcuts="Alt+ArrowLeft Alt+ArrowRight Alt+ArrowUp Alt+ArrowDown"
            onPointerDown={(event) => begin(event, id)}
            onPointerMove={track}
            onPointerUp={finish}
            onPointerCancel={clear}
            onLostPointerCapture={clear}
            onKeyDown={(event) => keyboard(event, id)}
          >
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" fill="currentColor">
              <circle cx="5" cy="4" r="1.2" />
              <circle cx="11" cy="4" r="1.2" />
              <circle cx="5" cy="8" r="1.2" />
              <circle cx="11" cy="8" r="1.2" />
              <circle cx="5" cy="12" r="1.2" />
              <circle cx="11" cy="12" r="1.2" />
            </svg>
          </button>
        </div>
      ))}
      <span className="widget-grid-announcement" role="status">
        {spoken}
      </span>
    </div>
  );
}
