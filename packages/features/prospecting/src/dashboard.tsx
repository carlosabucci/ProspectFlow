import { useEffect, useRef, useState } from 'react';
import { api, subscribeEvents } from '@prospectflow/api-client';
import { numberFormatter, translate, translateExisting } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { Button, DraggableWidgetGrid, PageHeader } from '@prospectflow/ui-kit';
import { applyActivity, emptySnapshot, readEvent, series } from './activity.ts';
import type { Activity, Metric, Snapshot } from './activity.ts';
import { Settings } from './settings.tsx';
import type { Search } from './settings.tsx';
import { ResultBreakdown } from './result-breakdown/index.ts';
import './styles.css';

const cards: ReadonlyArray<[Metric, TranslationKey, TranslationKey, string]> = [
  ['total', 'Total de Leads', 'Na busca atual', 'total'],
  ['wpp', 'WhatsApp', 'Links wa.me', 'wpp'],
  ['email', 'Email', 'Extraidos do site', 'email'],
  ['cnpj', 'CNPJ', 'Receita Federal', 'cnpj'],
  ['insta', 'Instagram', 'Handles extraidos', 'insta'],
  ['sem_site', 'Sem Site', 'Alta prioridade', 'sem'],
  ['social', 'So Social', 'Media prioridade', 'social'],
  ['site', 'Tem Site', 'Baixa prioridade', 'site'],
];

function fill(source: string, values: Record<string, number | string>) {
  return source.replace(/\{(\w+)\}/g, (placeholder, field: string) =>
    String(values[field] ?? placeholder),
  );
}

function Trend({ id, values, large }: { id: string; values: number[]; large?: boolean }) {
  const path = series(values);
  return (
    <svg
      id={id}
      className={`ui-series${large ? ' ui-series-large' : ''}`}
      style={path ? undefined : { display: 'none' }}
      aria-hidden="true"
      viewBox="0 0 320 64"
      preserveAspectRatio="none"
    >
      <path className="ui-series-area" d={path?.area ?? ''} />
      <path className="ui-series-line" d={path?.line ?? ''} />
    </svg>
  );
}

function Metrics({
  locale,
  snapshot,
  primary,
}: {
  locale: Locale;
  snapshot: Snapshot;
  primary?: boolean;
}) {
  const t = (key: TranslationKey) => translate(locale, key);
  const count = numberFormatter(locale);
  const cardRows = cards.slice(primary ? 0 : 4, primary ? 4 : 8);
  const storageKey = `prospectflow:widget-order:${primary ? 'primary' : 'coverage'}`;
  const [order, setOrder] = useState<string[]>(() => {
    const ids: string[] = cardRows.map(([, , , id]) => id);
    try {
      const cached: unknown = JSON.parse(localStorage.getItem(storageKey) ?? 'null');
      if (
        Array.isArray(cached) &&
        cached.length === ids.length &&
        new Set(cached).size === ids.length &&
        cached.every((id: unknown) => typeof id === 'string' && ids.includes(id))
      )
        return cached as string[];
    } catch {
      /* Preference is optional. */
    }
    return ids;
  });
  const widgets = cardRows.map(([key, title, caption, id]) => {
    const value = snapshot.values?.[key];
    const delta = (value ?? 0) - (snapshot.baseline?.[key] ?? 0);
    const progress = primary && key === 'total' ? snapshot.progress : undefined;
    return {
      id,
      label: t(title),
      content: (
        <div className={`ui-metric${key === 'total' ? ' ui-metric-accent' : ''}`}>
          <p className="ui-metric-label">{t(title)}</p>
          <div className="ui-metric-information">
            <span className="ui-metric-value" id={`s-${id}`}>
              {value === undefined ? '0' : count.format(value)}
            </span>
            <span
              className="prospecting-delta"
              id={`s-${id}-delta`}
              hidden={delta <= 0}
              title={delta > 0 ? t('Aumento desde a conexão ou o início da busca') : undefined}
            >
              {delta > 0 ? `+${count.format(delta)}` : ''}
            </span>
          </div>
          <p className="ui-metric-description">
            {progress ? fill(t('{current}/{total} buscas'), progress) : t(caption)}
          </p>
          {primary && <Trend id={`s-${id}-trend`} values={snapshot.history[key] ?? []} />}
        </div>
      ),
    };
  });
  return (
    <DraggableWidgetGrid
      label={t(primary ? 'Resultados da busca' : 'Detalhes de cobertura')}
      handleLabel={(name) => fill(t('Mover {name}'), { name })}
      announcement={(name, position, total) =>
        fill(t('{name} movido para {position} de {total}.'), { name, position, total })
      }
      items={order.flatMap((id) => widgets.find((widget) => widget.id === id) ?? [])}
      onReorder={(ids) => {
        setOrder(ids);
        try {
          localStorage.setItem(storageKey, JSON.stringify(ids));
        } catch {
          /* Preference is optional. */
        }
      }}
    />
  );
}

function searchSummary(search: Search, locale: Locale) {
  const t = (key: TranslationKey) => translate(locale, key);
  const { cidades, nichos, max_leads, cnpj, retype, retype_prioridades } = search;
  const main = fill(
    t(
      '{total} buscas: {cities} cidades × {industries} nichos.\nAté {limit} leads por busca. CNPJ: {cnpj}.',
    ),
    {
      total: cidades.length * nichos.length,
      cities: cidades.length,
      industries: nichos.length,
      limit: max_leads ?? 30,
      cnpj: t(cnpj ? 'Sim' : 'Não'),
    },
  );
  return retype
    ? `${main}\nRetype: ${(retype_prioridades ?? []).map((priority) => translateExisting(locale, priority)).join(' + ')}`
    : main;
}

export function Dashboard({ locale, readOnly }: { locale: Locale; readOnly: boolean }) {
  const t = (key: TranslationKey) => translate(locale, key);
  const [snapshot, setSnapshot] = useState(emptySnapshot);
  const [search, setSearch] = useState<Search>({ cidades: [], nichos: [] });
  const [candidate, setCandidate] = useState<Search>();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [filesVersion, setFilesVersion] = useState(0);
  const settings = useRef<HTMLDetailsElement>(null);
  const confirmation = useRef<HTMLDialogElement>(null);
  const focusSettings = useRef(false);
  const note = (activity: Activity) => setSnapshot((before) => applyActivity(before, activity));

  useEffect(() => {
    if (readOnly) return;
    return subscribeEvents('/api/stream', (message) => {
      setSnapshot((before) => readEvent(before, message));
      if (
        message &&
        typeof message === 'object' &&
        'type' in message &&
        message.type === 'file_added'
      )
        setFilesVersion((before) => before + 1);
      if (
        message !== null &&
        typeof message === 'object' &&
        'type' in message &&
        (message.type === 'running' || message.type === 'init')
      )
        setStopping(false);
    });
  }, [readOnly]);

  useEffect(() => {
    if (candidate && confirmation.current && !confirmation.current.open) {
      confirmation.current.returnValue = 'cancel';
      confirmation.current.showModal();
    }
  }, [candidate]);

  useEffect(() => {
    if (settingsOpen && focusSettings.current) {
      settings.current?.querySelector('summary')?.focus();
      focusSettings.current = false;
    }
  }, [settingsOpen]);

  function stageSearch() {
    if (readOnly || snapshot.running) return;
    if (!search.cidades.length || !search.nichos.length) {
      note({
        message: t(
          search.cidades.length
            ? 'Selecione pelo menos um nicho.'
            : 'Selecione pelo menos uma cidade.',
        ),
        level: 'warn',
      });
      if (settingsOpen) settings.current?.querySelector('summary')?.focus();
      else {
        focusSettings.current = true;
        setSettingsOpen(true);
      }
      return;
    }
    setCandidate(search);
  }

  async function start(approved: Search) {
    if (readOnly || snapshot.running) return;
    setSnapshot((before) => ({ ...before, running: true, activity: undefined }));
    try {
      const { data, error, response } = await api.POST('/api/start', { body: approved });
      if (!response.ok || error || !data?.ok) {
        setSnapshot((before) => ({
          ...before,
          running: false,
          progress: undefined,
          activity: {
            level: 'error',
            message: error?.error || t('Não foi possível iniciar a busca.'),
          },
        }));
      }
    } catch {
      note({
        level: 'error',
        message: t('Não foi possível confirmar se a busca iniciou. Verifique a conexão.'),
      });
    }
  }

  async function stop() {
    if (readOnly || stopping || !snapshot.running) return;
    setStopping(true);
    try {
      const { response } = await api.POST('/api/stop');
      if (!response.ok) throw new Error('Stop request failed');
    } catch {
      setStopping(false);
      note({ level: 'error', message: t('Não foi possível consultar os dados.') });
    }
  }

  const progress = snapshot.progress;
  const searchButton = (
    <div className="prospecting-actions">
      <Button
        aria-controls="prospecting-settings"
        aria-expanded={settingsOpen}
        onClick={() => {
          if (!settingsOpen) focusSettings.current = true;
          setSettingsOpen(!settingsOpen);
        }}
      >
        {t('Configurar busca')}
      </Button>
      <Button
        className="prospecting-primary"
        disabled={readOnly || snapshot.running}
        onClick={stageSearch}
      >
        {t('Iniciar Scraping')}
      </Button>
      <Button disabled={readOnly || !snapshot.running || stopping} onClick={() => void stop()}>
        {t('Parar')}
      </Button>
    </div>
  );

  return (
    <div className="prospecting">
      <PageHeader
        title={t('Painel de prospecção')}
        subtitle={t('Use os filtros para ajustar a busca e acompanhe os resultados abaixo.')}
        actions={searchButton}
        titleId="prospecting-heading"
      />
      <Metrics snapshot={snapshot} locale={locale} primary />
      <div className="prospecting-overview">
        <section className="ui-panel" aria-labelledby="activity-heading">
          <header className="ui-panel-header">
            <h2 id="activity-heading">{t('Acompanhamento')}</h2>
            <span className="ui-badge">
              {t(
                snapshot.running ? 'Rodando...' : snapshot.interrupted ? 'Interrompido' : 'Pronto',
              )}
            </span>
          </header>
          <div className="ui-panel-body">
            <div hidden={(snapshot.history.total?.length ?? 0) < 2} id="dashboard-chart">
              <p>{t('Leads registrados nas últimas atualizações desta sessão.')}</p>
              <Trend id="dashboard-leads-trend" values={snapshot.history.total ?? []} large />
            </div>
            {(snapshot.history.total?.length ?? 0) < 2 && (
              <p className="prospecting-chart-empty">
                {t('Gráfico disponível após duas atualizações diferentes.')}
              </p>
            )}
            {progress && (
              <div className="prospecting-progress">
                <label htmlFor="prospecting-progress">{progress.label}</label>
                <span>{progress.percent}%</span>
                <progress
                  id="prospecting-progress"
                  max={100}
                  value={progress.percent}
                  aria-valuenow={progress.percent}
                />
              </div>
            )}
            <div
              role="status"
              className="prospecting-activity"
              data-level={snapshot.activity?.level}
            >
              <span>
                {snapshot.activity?.message ??
                  t('Configure cidades e nichos para iniciar uma busca.')}
              </span>
              {snapshot.activity?.time && <time>{snapshot.activity.time}</time>}
            </div>
          </div>
        </section>
        <section className="ui-panel" aria-labelledby="prospecting-breakdown-heading">
          <header className="ui-panel-header">
            <h2 id="prospecting-breakdown-heading">{t('Resumo da busca')}</h2>
          </header>
          <dl className="ui-panel-body prospecting-breakdown">
            {cards.map(([key, label]) => (
              <div key={key}>
                <dt>{t(label)}</dt>
                <dd>{numberFormatter(locale).format(snapshot.values?.[key] ?? 0)}</dd>
              </div>
            ))}
          </dl>
        </section>
      </div>
      <Metrics snapshot={snapshot} locale={locale} />
      <ResultBreakdown locale={locale} version={filesVersion} />
      <section className="ui-panel" aria-labelledby="result-links-heading">
        <header className="ui-panel-header">
          <h2 id="result-links-heading">{t('Resultados da busca')}</h2>
        </header>
        <div className="ui-panel-body">
          <p>{t('Abra a Central para filtrar leads ou consulte as planilhas da busca.')}</p>
          <div className="prospecting-actions">
            <a className="ui-button" href={`/central?lang=${locale}`}>
              {t('Central de Leads')}
            </a>
            <a className="ui-button" href={`/?tab=planilhas&lang=${locale}`}>
              {t('Ver planilhas')}
            </a>
          </div>
        </div>
      </section>
      <Settings
        locale={locale}
        open={settingsOpen}
        setOpen={setSettingsOpen}
        settingsRef={settings}
        onSearch={setSearch}
      />
      <dialog
        className="ui-dialog prospecting-confirm"
        aria-labelledby="prospecting-confirm-title"
        aria-describedby="prospecting-confirm-message"
        ref={confirmation}
        onClose={(event) => {
          const approved = event.currentTarget.returnValue === 'confirm' ? candidate : undefined;
          setCandidate(undefined);
          if (approved) void start(approved);
        }}
      >
        <form method="dialog">
          <h2 id="prospecting-confirm-title">{t('Iniciar busca?')}</h2>
          <p id="prospecting-confirm-message">{candidate && searchSummary(candidate, locale)}</p>
          <div className="prospecting-actions">
            <Button type="submit" value="cancel" autoFocus>
              {t('Cancelar')}
            </Button>
            <Button className="prospecting-primary" type="submit" value="confirm">
              {t('Iniciar Scraping')}
            </Button>
          </div>
        </form>
      </dialog>
    </div>
  );
}
