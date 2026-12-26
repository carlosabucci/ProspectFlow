import { useCallback, useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { api } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { numberFormatter, translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { PageHeader } from '@prospectflow/ui-kit';
import './crm.css';

type Lead = components['schemas']['CrmLead'];
const categories = [
  ['prospectado', 'Prospectados'],
  ['contatado', 'Contatados'],
  ['interessado', 'Interessados'],
  ['proposta_enviada', 'Proposta enviada'],
  ['fechado', 'Fechados'],
  ['perdido', 'Perdidos'],
] as const;
const known = new Set<string>(categories.map(([stage]) => stage));

export function LeadBoard({ locale, readOnly = false }: { locale: Locale; readOnly?: boolean }) {
  const t = (source: string) => translateExisting(locale, source);
  const count = numberFormatter(locale);
  const [all, setAll] = useState<Lead[]>([]);
  const [filter, setFilter] = useState('');
  const [search, setSearch] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [selected, setSelected] = useState<Lead>();
  const [stage, setStage] = useState('prospectado');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  const refresh = useRef<HTMLButtonElement>(null);
  const board = useRef<HTMLDivElement>(null);
  const pending = useRef<AbortController>(null);
  const restoreId = useRef<string>(undefined);
  const reload = useCallback(async () => {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setError(false);
    try {
      const result = await api.GET('/api/crm', { signal: controller.signal });
      if (!result.data || !Array.isArray(result.data.leads)) throw new Error('CRM unavailable');
      if (!controller.signal.aborted) setAll(result.data.leads);
    } catch {
      if (!controller.signal.aborted) setError(true);
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }, []);
  useEffect(() => {
    void reload();
    return () => pending.current?.abort();
  }, [reload]);
  useEffect(() => {
    if (selected && dialog.current && !dialog.current.open) dialog.current.showModal();
  }, [selected]);
  useEffect(() => {
    if (busy || !restoreId.current || selected) return;
    const button = [...(board.current?.querySelectorAll('button[data-lead]') ?? [])].find(
      (item) => item.getAttribute('data-lead') === restoreId.current,
    );
    if (button instanceof HTMLButtonElement) button.focus();
    else refresh.current?.focus();
    restoreId.current = undefined;
  }, [busy, selected, all]);
  const query = search.trim().toLocaleLowerCase(locale);
  const matches = all.filter(
    (lead) =>
      (!filter || lead.status === filter) &&
      [lead.nome, lead.cidade, lead.email, lead.nicho].some((text) =>
        text?.toLocaleLowerCase(locale).includes(query),
      ),
  );
  const closed = all.filter((lead) => lead.status === 'fechado').length;
  const lost = all.filter((lead) => lead.status === 'perdido').length;
  const status = busy
    ? 'Carregando leads…'
    : error
      ? 'Não foi possível carregar os leads. Tente atualizar'
      : matches.length
        ? ''
        : all.length
          ? 'Nenhum lead corresponde aos filtros'
          : 'Nenhum lead nas planilhas';
  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selected?.id || readOnly || saving) return;
    setSaving(true);
    setSaveError(false);
    try {
      const result = await api.PATCH('/api/crm/status', {
        body: { id: selected.id, status: stage, notas: notes },
      });
      if (!result.data?.ok) throw new Error('CRM update failed');
      restoreId.current = selected.id;
      const request = reload();
      dialog.current?.close();
      await request;
    } catch {
      setSaveError(true);
    } finally {
      setSaving(false);
    }
  };
  return (
    <section className="crm-page" id="page-crm" aria-labelledby="crmTitle">
      <PageHeader
        title={t('CRM de leads')}
        subtitle={t('Organize os leads das planilhas por etapa comercial')}
        level={2}
        titleId="crmTitle"
        actions={
          <button
            className="btn-secondary crm-control"
            type="button"
            id="crmRefresh"
            ref={refresh}
            disabled={busy}
            onClick={() => void reload()}
          >
            {t('Atualizar')}
          </button>
        }
      />
      <dl className="crm-stats" aria-label={t('Resumo do CRM')}>
        <div>
          <dt>Total</dt>
          <dd id="crmStatTotal">{count.format(all.length)}</dd>
        </div>
        <div>
          <dt>{t('Em andamento')}</dt>
          <dd id="crmStatAndamento">{count.format(all.length - closed - lost)}</dd>
        </div>
        <div>
          <dt>{t('Fechados')}</dt>
          <dd id="crmStatGanhos">{count.format(closed)}</dd>
        </div>
        <div>
          <dt>{t('Perdidos')}</dt>
          <dd id="crmStatPerdidos">{count.format(lost)}</dd>
        </div>
      </dl>
      <div className="crm-toolbar">
        <label>
          {t('Buscar lead')}
          <input
            id="crmSearch"
            type="search"
            placeholder={t('Nome, cidade ou e-mail')}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <label>
          Status
          <select id="crmFilter" value={filter} onChange={(event) => setFilter(event.target.value)}>
            <option value="">{t('Todos os status')}</option>
            {categories.map(([id, label]) => (
              <option key={id} value={id}>
                {t(label)}
              </option>
            ))}
          </select>
        </label>
        {(search || filter) && (
          <button
            className="btn-secondary crm-control"
            type="button"
            onClick={() => {
              setSearch('');
              setFilter('');
            }}
          >
            {t('Limpar seleção')}
          </button>
        )}
      </div>
      <p className="crm-message" id="crmMessage" aria-live="polite">
        {t(status)}
      </p>
      <p className="crm-scroll-hint">{t('Deslize o quadro para ver as outras etapas')}</p>
      <div className="crm-scroll" tabIndex={0} role="region" aria-label={t('Etapas do CRM')}>
        <div id="kanbanBoard" className="crm-board" ref={board}>
          {categories
            .filter(([id]) => !filter || id === filter)
            .map(([id, label]) => {
              const section = matches.filter(
                (lead) => lead.status === id || (id === 'prospectado' && !known.has(lead.status)),
              );
              return (
                <section key={id} className="crm-column" data-status={id}>
                  <header>
                    <h3>{t(label)}</h3>
                    <span className="crm-count">{count.format(section.length)}</span>
                  </header>
                  {!section.length && <p className="crm-empty">{t('Sem leads nesta etapa')}</p>}
                  {section.map((lead, index) => (
                    <button
                      key={`${lead.id}-${index}`}
                      type="button"
                      className="crm-card"
                      data-lead={lead.id}
                      onClick={(event) => {
                        opener.current = event.currentTarget;
                        setStage(known.has(lead.status) ? lead.status : 'prospectado');
                        setNotes(lead.notas || '');
                        setSaveError(false);
                        setSelected(lead);
                      }}
                    >
                      <strong>{lead.nome || t('Lead sem nome')}</strong>
                      {[lead.cidade, lead.nicho].some(Boolean) && (
                        <span className="crm-meta">
                          {[lead.cidade, lead.nicho].filter(Boolean).join(' · ')}
                        </span>
                      )}
                      {lead.notas && <span className="crm-note">{lead.notas}</span>}
                    </button>
                  ))}
                </section>
              );
            })}
        </div>
      </div>
      <dialog
        ref={dialog}
        id="crmModal"
        className="crm-dialog"
        aria-labelledby="crmLeadNome"
        onCancel={(event) => {
          if (saving) event.preventDefault();
        }}
        onClose={() => {
          setSelected(undefined);
          if (!restoreId.current) opener.current?.focus();
        }}
      >
        <form id="crmLeadForm" onSubmit={(event) => void save(event)}>
          <header>
            <div>
              <h3 id="crmLeadNome">{selected?.nome || t('Lead sem nome')}</h3>
              <p id="crmLeadDetails">
                {[selected?.cidade, selected?.email, selected?.wpp].filter(Boolean).join(' · ')}
              </p>
            </div>
            <button
              type="button"
              className="btn-secondary crm-control"
              disabled={saving}
              data-close-crm=""
              onClick={() => dialog.current?.close()}
            >
              {t('Fechar')}
            </button>
          </header>
          <label>
            Status
            <select
              id="crmLeadStatus"
              disabled={readOnly || saving}
              value={stage}
              onChange={(event) => setStage(event.target.value)}
            >
              {categories.map(([id, label]) => (
                <option key={id} value={id}>
                  {t(label)}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t('Nota')}
            <textarea
              id="crmLeadNota"
              rows={3}
              readOnly={readOnly || saving}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
            />
          </label>
          <p id="crmSaveMessage" className="crm-message" role="status">
            {t(
              saving
                ? 'Salvando…'
                : saveError
                  ? 'Não foi possível salvar. Confira sua conexão e tente novamente'
                  : !readOnly && selected && !selected.id
                    ? 'A planilha não tem um e-mail ou telefone para este lead'
                    : '',
            )}
          </p>
          {readOnly ? (
            <p className="crm-demo-hint">{t('A demonstração não salva alterações')}</p>
          ) : (
            <button
              type="submit"
              id="crmSave"
              className="btn-primary crm-control"
              disabled={saving || !selected?.id}
            >
              {t('Salvar')}
            </button>
          )}
        </form>
      </dialog>
    </section>
  );
}
