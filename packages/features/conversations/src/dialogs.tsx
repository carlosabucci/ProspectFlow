import { useEffect, useRef, useState } from 'react';
import { api } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { translate } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { Button, Input } from '@prospectflow/ui-kit';

type Configuration = Required<components['schemas']['ConversationConfiguration']>;
const fields = [
  'nome_agente',
  'empresa',
  'objetivo',
  'regras_extras',
  'servicos',
  'system_prompt_custom',
] as const;
const panels = [
  ['basic', 'Básico'],
  ['services', 'Serviços'],
  ['prompt', 'Prompt Avançado'],
] as const;
const labels: Record<(typeof fields)[number], TranslationKey> = {
  nome_agente: 'Nome do Agente',
  empresa: 'Nome da Empresa',
  objetivo: 'Objetivo da conversa',
  regras_extras: 'Regras extras',
  servicos: 'Serviços oferecidos',
  system_prompt_custom: 'System Prompt customizado',
};
const panelFields = { basic: fields.slice(0, 4), services: [fields[4]], prompt: [fields[5]] };
const blank: Configuration = {
  nome_agente: '',
  empresa: '',
  objetivo: '',
  regras_extras: '',
  servicos: '',
  system_prompt_custom: '',
};

function normalized(data: Partial<Configuration>): Configuration {
  return Object.fromEntries(
    fields.map((key) => [key, typeof data[key] === 'string' ? data[key] : '']),
  ) as Configuration;
}

export function ConversationDialogs({ locale, readOnly }: { locale: Locale; readOnly: boolean }) {
  const t = (key: TranslationKey) => translate(locale, key);
  const [view, setView] = useState<'config' | 'history'>();
  const [panel, setPanel] = useState<(typeof panels)[number][0]>('basic');
  const [config, setConfig] = useState(blank);
  const [history, setHistory] = useState<components['schemas']['ConversationHistoryEntry'][]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');
  const [saved, setSaved] = useState('');
  const settings = useRef<HTMLDialogElement>(null);
  const records = useRef<HTMLDialogElement>(null);
  const settingsButton = useRef<HTMLButtonElement>(null);
  const recordsButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const dialog =
      view === 'config' ? settings.current : view === 'history' ? records.current : null;
    if (dialog && !dialog.open) dialog.showModal();
  }, [view]);

  async function open(next: 'config' | 'history') {
    if (readOnly || loading) return;
    setLoading(true);
    setNotice('');
    try {
      if (next === 'config') {
        const { data } = await api.GET('/api/autoconversa/config');
        if (!data) throw new Error('Settings unavailable');
        setConfig(normalized(data));
        setPanel('basic');
        setSaved('');
      } else {
        const { data } = await api.GET('/api/autoconversa/historico');
        if (!data) throw new Error('History unavailable');
        setHistory(data.conversas);
        setTotal(data.total);
      }
      setView(next);
    } catch {
      setNotice(
        t(
          next === 'config'
            ? 'Não foi possível carregar a configuração.'
            : 'Não foi possível consultar os dados.',
        ),
      );
    } finally {
      setLoading(false);
    }
  }

  async function save() {
    if (readOnly || saving) return;
    setSaving(true);
    setSaved('');
    try {
      const { data, error } = await api.POST('/api/autoconversa/config', { body: config });
      setSaved(
        data?.ok
          ? t('Configuração salva com sucesso.')
          : error?.error || t('Não foi possível consultar os dados.'),
      );
    } catch {
      setSaved(t('Não foi possível consultar os dados.'));
    } finally {
      setSaving(false);
    }
  }

  const close = (which: 'config' | 'history') => {
    setView(undefined);
    (which === 'config' ? settingsButton : recordsButton).current?.focus();
  };

  const update = (field: keyof Configuration, value: string) =>
    setConfig((before) => ({ ...before, [field]: value }));
  return (
    <>
      <div className="conversations-actions">
        <Button
          ref={recordsButton}
          disabled={readOnly || loading}
          onClick={() => void open('history')}
        >
          {t('📋 Ver conversas')}
        </Button>
        <Button
          ref={settingsButton}
          disabled={readOnly || loading}
          onClick={() => void open('config')}
        >
          {t('⚙️ Configurar Agente')}
        </Button>
        {total > 0 && (
          <small>
            {total} {t('Conversas')}
          </small>
        )}
      </div>
      {notice && <p role="alert">{notice}</p>}
      <dialog
        className="ui-dialog conversations-dialog"
        ref={settings}
        aria-labelledby="agent-settings-title"
        onClose={() => close('config')}
      >
        <header>
          <h2 id="agent-settings-title">{t('⚙️ Configurar Agente')}</h2>
          <Button
            type="button"
            aria-label={t('Fechar')}
            autoFocus
            onClick={() => settings.current?.close()}
          >
            ×
          </Button>
        </header>
        <div className="conversations-actions" role="group" aria-label={t('⚙️ Configurar Agente')}>
          {panels.map(([id, label]) => (
            <Button
              key={id}
              aria-pressed={panel === id}
              aria-controls={`settings-panel-${id}`}
              onClick={() => setPanel(id)}
            >
              {t(label)}
            </Button>
          ))}
        </div>
        {panels.map(([id]) => (
          <div
            key={id}
            id={`settings-panel-${id}`}
            className="conversations-fields"
            hidden={panel !== id}
          >
            {panelFields[id].map((field) => (
              <label key={field}>
                {t(labels[field])}
                {field === 'regras_extras' ||
                field === 'servicos' ||
                field === 'system_prompt_custom' ? (
                  <textarea
                    rows={field === 'regras_extras' ? 3 : 8}
                    value={config[field]}
                    onChange={(event) => update(field, event.currentTarget.value)}
                  />
                ) : (
                  <Input
                    value={config[field]}
                    onChange={(event) => update(field, event.currentTarget.value)}
                  />
                )}
              </label>
            ))}
          </div>
        ))}
        <div className="conversations-actions">
          <Button onClick={() => settings.current?.close()}>{t('Cancelar')}</Button>
          <Button disabled={readOnly || saving} onClick={() => void save()}>
            {t(saving ? 'Salvando…' : '💾 Salvar')}
          </Button>
        </div>
        {saved && <p role="status">{saved}</p>}
      </dialog>
      <dialog
        className="ui-dialog conversations-dialog"
        ref={records}
        aria-labelledby="conversation-history-title"
        onClose={() => close('history')}
      >
        <header>
          <h2 id="conversation-history-title">{t('📋 Histórico de Conversas')}</h2>
          <Button aria-label={t('Fechar')} autoFocus onClick={() => records.current?.close()}>
            ×
          </Button>
        </header>
        <p>
          {total} {t('Conversas')}
        </p>
        {!history.length ? (
          <p>{t('Nenhuma conversa registrada ainda.')}</p>
        ) : (
          <ol className="conversation-history">
            {history.map((entry, index) => (
              <li key={entry.numero ?? index}>
                <strong>
                  {entry.status === 'ativo'
                    ? '🟢'
                    : entry.status === 'sem_interesse'
                      ? '🔴'
                      : entry.status === 'fechado'
                        ? '⚫'
                        : '🟡'}{' '}
                  {entry.nome}
                </strong>{' '}
                <time>{entry.ultima_ts}</time>
                <p>{[entry.nicho, entry.cidade, entry.numero].filter(Boolean).join(' · ')}</p>
                <blockquote>
                  {entry.ultima_de === 'nos' ? '📤' : '📥'} {entry.ultima_msg}
                </blockquote>
                <small>
                  {entry.total_eles ?? 0} ↙ · {entry.total_nos ?? 0} ↗
                </small>
              </li>
            ))}
          </ol>
        )}
      </dialog>
    </>
  );
}
