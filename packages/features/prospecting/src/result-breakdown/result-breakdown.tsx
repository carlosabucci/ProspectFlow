import { useEffect, useState } from 'react';
import { api } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { numberFormatter, translate } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { Input } from '@prospectflow/ui-kit';

type Workbooks = components['schemas']['WorkbookSummary'][];
type Bucket = { day: string; files: number; rows?: number };

export function summarizeWorkbooks(files: Workbooks): Bucket[] {
  const days = new Map<string, Bucket>();
  for (const file of files) {
    const match = /^(\d{2})\/(\d{2})\/(\d{4})(?:\s|$)/.exec(file.date);
    if (!match) continue;
    const day = `${match[3]}-${match[2]}-${match[1]}`;
    const date = new Date(`${day}T00:00:00Z`);
    if (!Number.isFinite(date.valueOf()) || !date.toISOString().startsWith(day)) continue;
    const prior = days.get(day);
    const rows =
      typeof file.rows === 'number' &&
      Number.isSafeInteger(file.rows) &&
      file.rows >= 0 &&
      (!prior || prior.rows !== undefined)
        ? (prior?.rows ?? 0) + file.rows
        : undefined;
    days.set(day, { day, rows, files: (prior?.files ?? 0) + 1 });
  }
  return [...days.values()].sort((left, right) => right.day.localeCompare(left.day));
}

export function ResultBreakdown({ locale, version }: { locale: Locale; version: number }) {
  const [days, setDays] = useState<Bucket[]>([]);
  const [selected, setSelected] = useState('');
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading');
  const t = (key: Parameters<typeof translate>[1]) => translate(locale, key);
  const counts = numberFormatter(locale);
  const dateLabel = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'UTC' });

  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/leads', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        if (data) {
          setDays(summarizeWorkbooks(data.files));
          setState('ready');
        } else setState('error');
      })
      .catch(() => {
        if (!controller.signal.aborted) setState('error');
      });
    return () => controller.abort();
  }, [version]);

  const visible = (selected ? days.filter(({ day }) => day === selected) : days).slice(0, 14);
  const previous = selected ? days.findIndex(({ day }) => day === selected) : 0;
  const earlier = previous >= 0 ? days[previous + 1] : undefined;
  const current = visible[0];

  return (
    <section className="ui-panel results-breakdown" aria-labelledby="result-breakdown-heading">
      <header className="ui-panel-header">
        <h2 id="result-breakdown-heading">{t('Planilhas por data de atualização')}</h2>
      </header>
      <div className="ui-panel-body">
        <p>{t('Contagem de planilhas e linhas pela data da última atualização do arquivo.')}</p>
        <label className="breakdown-date">
          {t('Filtrar por data')}
          <Input
            type="date"
            value={selected}
            onChange={(event) => setSelected(event.currentTarget.value)}
          />
        </label>
        {state === 'loading' && <p>{t('Carregando...')}</p>}
        {state === 'error' && <p role="alert">{t('Não foi possível consultar os dados.')}</p>}
        {state === 'ready' &&
          (visible.length ? (
            <>
              <table>
                <thead>
                  <tr>
                    <th scope="col">{t('Data')}</th>
                    <th scope="col">{t('Planilhas')}</th>
                    <th scope="col">{t('Linhas')}</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map(({ day, files, rows }) => (
                    <tr key={day}>
                      <th scope="row">
                        <time dateTime={day}>{dateLabel.format(new Date(`${day}T00:00:00Z`))}</time>
                      </th>
                      <td>{counts.format(files)}</td>
                      <td>{rows === undefined ? '—' : counts.format(rows)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {current?.rows !== undefined && earlier?.rows !== undefined && (
                <p className="breakdown-compare">
                  {t('Diferença de linhas em relação a {date}: {count}')
                    .replace('{date}', dateLabel.format(new Date(`${earlier.day}T00:00:00Z`)))
                    .replace(
                      '{count}',
                      numberFormatter(locale, { signDisplay: 'exceptZero' }).format(
                        current.rows - earlier.rows,
                      ),
                    )}
                </p>
              )}
            </>
          ) : (
            <p>{t('Sem planilhas para a data selecionada.')}</p>
          ))}
      </div>
    </section>
  );
}
