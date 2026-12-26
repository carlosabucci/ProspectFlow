import { useEffect, useState } from 'react';
import { api } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { PageHeader } from '@prospectflow/ui-kit';
import './report.css';

type Report = components['schemas']['OutreachReport'];
const levels = new Set(['success', 'error', 'warn', 'info']);

export function OutreachReport({ locale }: { locale: Locale }) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState<string>();
  const t = (source: string) => translateExisting(locale, source);
  useEffect(() => {
    const controller = new AbortController();
    const refresh = async () => {
      try {
        const result = await api.GET('/api/send/relatorio', { signal: controller.signal });
        if (!result.data) throw new Error(String(result.response.status));
        if (!controller.signal.aborted) {
          setReport(result.data);
          setError(undefined);
        }
      } catch (problem) {
        if (!controller.signal.aborted)
          setError(problem instanceof Error ? problem.message : String(problem));
      }
    };
    void refresh();
    const timer = window.setInterval(() => void refresh(), 5000);
    return () => {
      controller.abort();
      window.clearInterval(timer);
    };
  }, []);
  const title = t('Relatório de envios');
  useEffect(() => {
    document.title = `${title} · ProspectFlow`;
  }, [title]);
  const metrics = [
    ['c-total', 'Total', (report?.stats.whatsapp ?? 0) + (report?.stats.emails ?? 0)],
    ['c-wa', 'WhatsApp', report?.stats.whatsapp ?? 0],
    ['c-email', 'Email', report?.stats.emails ?? 0],
    ['c-err', 'Erros', report?.stats.errors ?? 0],
  ] as const;
  return (
    <>
      <PageHeader title={title} subtitle={t('Veja os totais e o registro recente dos envios.')} />
      <div className="ui-metric-grid report-metrics">
        {metrics.map(([id, label, value]) => (
          <div
            key={id}
            className={`stat-card ui-metric${id === 'c-total' ? ' ui-metric-accent' : ''}`}
          >
            <div className="stat-label ui-metric-label">
              <span>{t(label)}</span>
            </div>
            <div className="ui-metric-information">
              <strong className="stat-value ui-metric-value" id={id}>
                {report ? value : '–'}
              </strong>
            </div>
          </div>
        ))}
      </div>
      <section className="ui-panel" aria-labelledby="report-activity">
        <header className="ui-panel-header">
          <h2 id="report-activity">{t('Atividade recente')}</h2>
        </header>
        <div className="ui-panel-body">
          <ul
            className="ui-timeline"
            id="logs-container"
            tabIndex={0}
            aria-labelledby="report-activity"
          >
            {report &&
              [...report.logs].reverse().map((entry, index) => (
                <li className="ui-timeline-entry" key={`${entry.ts}-${index}`}>
                  <span className="report-log-ts">{entry.ts}</span>
                  <span className={`log-msg lvl-${levels.has(entry.level) ? entry.level : 'info'}`}>
                    {entry.msg}
                  </span>
                </li>
              ))}
          </ul>
          <p id="report-empty" hidden={Boolean(report?.logs.length)}>
            {t(report ? 'Nenhum envio registrado ainda.' : 'Carregando...')}
          </p>
        </div>
      </section>
      <div className="refresh-ts">
        {t('Atualiza a cada 5 s:')}{' '}
        <span id="last-ts">{error ? `${t('Erro')}: ${error}` : (report?.ts ?? '-')}</span>
      </div>
    </>
  );
}
