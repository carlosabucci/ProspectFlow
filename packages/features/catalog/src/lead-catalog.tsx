import { useEffect, useRef, useState } from 'react';
import { api } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { PageHeader } from '@prospectflow/ui-kit';
import './catalog.css';

type Catalog = components['schemas']['CatalogPage'];
type Filters = { cidade: string; prio: string; status: string };
const reset: Filters = { cidade: '', prio: '', status: '' };
const fields = ['Nome', 'Nicho', 'Cidade', 'Prioridade', 'Status', 'Arquivo'];

export function LeadCatalog({ locale }: { locale: Locale }) {
  const t = (source: string) => translateExisting(locale, source);
  const [filters, setFilters] = useState(reset);
  const [query, setQuery] = useState({ filters: reset, number: 1 });
  const [result, setResult] = useState<Catalog>();
  const [cities, setCities] = useState<string[]>([]);
  const [busy, setBusy] = useState(true);
  const [filterError, setFilterError] = useState(false);
  const [error, setError] = useState<string>();
  const current = useRef<AbortController>(null);
  const title = t('Central de Leads');
  useEffect(() => {
    document.title = `${title} · ProspectFlow`;
  }, [title]);
  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/leads/filtros', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        if (!data) setFilterError(true);
        else setCities(data.cidades);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFilterError(true);
      });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    setBusy(true);
    const active = Object.fromEntries(Object.entries(query.filters).filter(([, value]) => value));
    void api
      .GET('/api/leads/central', {
        params: { query: { ...active, page: query.number, per: 50 } },
        signal: controller.signal,
      })
      .then(({ data, error: problem }) => {
        if (controller.signal.aborted) return;
        if (!data)
          throw new Error(
            typeof problem?.error === 'string'
              ? problem.error
              : 'Não foi possível carregar os leads',
          );
        setResult(data);
        setError(undefined);
      })
      .catch((problem: unknown) => {
        if (!controller.signal.aborted)
          setError(problem instanceof Error ? problem.message : String(problem));
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, [query]);
  const search = (number: number, next: Filters = filters) => setQuery({ filters: next, number });
  const pagination = result
    ? t('Página {page} de {pages} ({total} leads)')
        .replace('{page}', String(result.page))
        .replace('{pages}', String(result.pages))
        .replace('{total}', String(result.total))
    : '';
  return (
    <>
      <PageHeader
        title={title}
        subtitle={t('Consulte os dados das planilhas e filtre os leads.')}
      />
      <div className="catalog-panel">
        <div className="filtros">
          <div className="filtro-grp">
            <label className="filtro-lbl" htmlFor="f-cidade">
              {t('Cidade')}
            </label>
            <select
              id="f-cidade"
              value={filters.cidade}
              onChange={(event) => setFilters({ ...filters, cidade: event.target.value })}
            >
              <option value="">{t('Todas')}</option>
              {cities.map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </div>
          <div className="filtro-grp">
            <label className="filtro-lbl" htmlFor="f-prio">
              {t('Prioridade')}
            </label>
            <select
              id="f-prio"
              value={filters.prio}
              onChange={(event) => setFilters({ ...filters, prio: event.target.value })}
            >
              <option value="">{t('Todas')}</option>
              {['Alta', 'Media', 'Baixa'].map((priority) => (
                <option key={priority} value={priority}>
                  {t(priority)}
                </option>
              ))}
            </select>
          </div>
          <div className="filtro-grp">
            <label className="filtro-lbl" htmlFor="f-status">
              {t('Status')}
            </label>
            <select
              id="f-status"
              value={filters.status}
              onChange={(event) => setFilters({ ...filters, status: event.target.value })}
            >
              <option value="">{t('Todos')}</option>
              <option value="nao_enviado">{t('Nao enviados')}</option>
              <option value="enviado">{t('Ja enviados')}</option>
            </select>
          </div>
          <button className="btn btn-primary" onClick={() => search(1)}>
            {t('Filtrar')}
          </button>
          <button
            className="btn btn-sec"
            onClick={() => {
              setFilters(reset);
              search(1, reset);
            }}
          >
            {t('Limpar')}
          </button>
        </div>
        <p id="catalog-filters-status" role="status">
          {filterError ? t('Não foi possível carregar as cidades.') : ''}
        </p>
        <div className="stats-bar" id="stats-bar">
          {result ? (
            <>
              <div className="stat-chip">
                <strong>{result.total}</strong> {t('total')}
              </div>
              <div className="stat-chip">
                <strong>{result.leads.filter((lead) => lead.enviado).length}</strong>{' '}
                {t('enviados')}
              </div>
            </>
          ) : (
            <div className="stat-chip">{t('Carregando...')}</div>
          )}
        </div>
        <p className="ui-scroll-hint" id="tabela-wrap-hint">
          {t('Deslize a tabela para ver mais colunas.')}
        </p>
        <div
          className="ui-scroll-region"
          id="tabela-wrap"
          role="region"
          aria-label={t('Tabela de leads')}
          aria-describedby="tabela-wrap-hint"
          aria-busy={busy}
          tabIndex={0}
        >
          {error ? (
            <div className="loading">
              {t('Erro')}: {t(error)}
            </div>
          ) : !result?.leads.length ? (
            <div className="loading">
              {t(result ? 'Nenhum lead encontrado.' : 'Carregando leads...')}
            </div>
          ) : (
            <table>
              <thead>
                <tr>
                  {fields.map((field) => (
                    <th key={field} scope="col">
                      {t(field)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.leads.map((lead, index) => (
                  <tr key={`${lead.arquivo}-${lead.nome}-${index}`}>
                    <td>
                      <span className="nome-cell" title={lead.nome}>
                        {lead.nome}
                      </span>
                    </td>
                    <td>{lead.nicho}</td>
                    <td>{lead.cidade}</td>
                    <td>
                      <span
                        className={`badge ${lead.prio.includes('Alta') ? 'b-alta' : lead.prio.includes('edia') ? 'b-media' : 'b-baixa'}`}
                      >
                        {t(lead.prio)}
                      </span>
                    </td>
                    <td>
                      <span className={`badge ${lead.enviado ? 'b-enviado' : 'b-nao'}`}>
                        {t(lead.enviado ? 'enviado' : 'pendente')}
                      </span>
                    </td>
                    <td>
                      <span className="arquivo-cell">{lead.arquivo}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <div className="paginacao" id="paginacao" hidden={!result}>
          <button
            className="pg-btn"
            id="pg-prev"
            disabled={!result || result.page <= 1}
            onClick={() => search((result?.page ?? 1) - 1)}
          >
            {t('Anterior')}
          </button>
          <span className="pg-info" id="pg-info">
            {pagination}
          </span>
          <button
            className="pg-btn"
            id="pg-next"
            disabled={!result || result.page >= result.pages}
            onClick={() => search((result?.page ?? 0) + 1)}
          >
            {t('Proxima')}
          </button>
        </div>
      </div>
    </>
  );
}
