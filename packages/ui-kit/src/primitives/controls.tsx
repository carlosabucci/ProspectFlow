import { useEffect, useRef } from 'react';
import type { ComponentPropsWithRef, ReactNode } from 'react';

function classes(...values: (string | undefined)[]) {
  return values.filter(Boolean).join(' ');
}

export function Button({ className, type = 'button', ...props }: ComponentPropsWithRef<'button'>) {
  return <button {...props} type={type} className={classes('ui-button', className)} />;
}

export function Input({ className, ...props }: ComponentPropsWithRef<'input'>) {
  return <input {...props} className={classes('ui-input', className)} />;
}

export function Select({ className, ...props }: ComponentPropsWithRef<'select'>) {
  return <select {...props} className={classes('ui-select', className)} />;
}

type DialogProps = {
  open: boolean;
  title: string;
  titleId: string;
  onClose: () => void;
  children: ReactNode;
};

export function Dialog({ open, title, titleId, onClose, children }: DialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) element.showModal();
    if (!open && element.open) element.close();
  }, [open]);
  return (
    <dialog ref={dialog} aria-labelledby={titleId} onClose={onClose} className="ui-dialog">
      <h2 id={titleId}>{title}</h2>
      {children}
    </dialog>
  );
}
