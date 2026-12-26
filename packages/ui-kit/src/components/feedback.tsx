import type { ReactNode } from 'react';

export function Toast({ children, urgent = false }: { children: ReactNode; urgent?: boolean }) {
  return (
    <div className="ui-toast" role={urgent ? 'alert' : 'status'}>
      {children}
    </div>
  );
}

export function EmptyState({ children, title }: { children?: ReactNode; title: string }) {
  return (
    <section className="ui-empty">
      <strong>{title}</strong>
      {children}
    </section>
  );
}

export function DataTable({
  label,
  headers,
  rows,
}: {
  label: string;
  headers: readonly string[];
  rows: ReadonlyArray<{ key: string; cells: readonly ReactNode[] }>;
}) {
  return (
    <div className="ui-scroll-region" role="region" aria-label={label} tabIndex={0}>
      <table aria-label={label} className="ui-data-table">
        <thead>
          <tr>
            {headers.map((header, index) => (
              <th key={index} scope="col">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              {row.cells.map((cell, index) => (
                <td key={index}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
