import type { ReactNode } from 'react';

type ShellProps = {
  logo: ReactNode;
  skipLabel: string;
  navigation: ReactNode;
  footer?: ReactNode;
  railControls?: ReactNode;
  context?: ReactNode;
  children: ReactNode;
  overlays?: ReactNode;
};

export function AppShell({
  logo,
  skipLabel,
  navigation,
  footer,
  railControls,
  context,
  children,
  overlays,
}: ShellProps) {
  return (
    <>
      <a href="#workspace-main" className="ui-skip">
        {skipLabel}
      </a>
      <aside className="ui-rail topbar" id="workspace-rail">
        <div className="ui-rail-head">
          {logo}
          {railControls}
        </div>
        {navigation}
        <div className="ui-rail-footer">{footer}</div>
      </aside>
      <main className="main workspace-page ui-main" id="workspace-main" tabIndex={-1}>
        <div className="ui-page-context">{context}</div>
        {children}
      </main>
      {overlays}
    </>
  );
}

export function PageHeader({
  title,
  subtitle,
  actions,
  titleId,
  level = 1,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  titleId?: string;
  level?: 1 | 2;
}) {
  const Tag = level === 1 ? 'h1' : 'h2';
  return (
    <header className="workspace-heading">
      <div className="ui-heading-text">
        <Tag id={titleId} tabIndex={titleId ? -1 : undefined}>
          {title}
        </Tag>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {actions && <div className="ui-heading-actions">{actions}</div>}
    </header>
  );
}
