import { useEffect, useRef, useState } from 'react';
import { api, emptyJob, readJobEvent, subscribeEvents } from '@prospectflow/api-client';
import { translate } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { Button, Input } from '@prospectflow/ui-kit';
import { ConversationDialogs } from './dialogs.tsx';
import './conversations.css';

export type ConversationOptions = {
  active: boolean;
  model: string;
  interval: number;
  pause: number;
};
const metrics = [
  ['respondidos', 'Respondidos'],
  ['bots_ignorados', 'Bots ignorados'],
  ['sem_interesse', 'Sem interesse'],
] as const;
const statKeys = metrics.map(([key]) => key);

export function Conversations({
  locale,
  readOnly,
  value,
  onChange,
}: {
  locale: Locale;
  readOnly: boolean;
  value: ConversationOptions;
  onChange: (value: ConversationOptions) => void;
}) {
  const t = (key: TranslationKey) => translate(locale, key);
  const [job, setJob] = useState(emptyJob<(typeof statKeys)[number]>);
  const [monitor, setMonitor] = useState(false);
  const [notice, setNotice] = useState('');
  const [pending, setPending] = useState(false);
  const activityLog = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/autoconversa/status', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted || !data) return;
        setJob((before) => readJobEvent(before, { ...data, type: 'init' }, statKeys, 300));
        setMonitor(!readOnly && data.running);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setNotice(translate(locale, 'Não foi possível carregar o status do Auto Conversa.'));
      });
    return () => controller.abort();
  }, [locale, readOnly]);

  useEffect(() => {
    if (readOnly || !monitor) return;
    return subscribeEvents('/api/autoconversa/stream', (message) =>
      setJob((before) => readJobEvent(before, message, statKeys, 300)),
    );
  }, [readOnly, monitor]);

  useEffect(() => {
    if (activityLog.current) activityLog.current.scrollTop = activityLog.current.scrollHeight;
  }, [job.activity]);

  async function setRunning(running: boolean) {
    if (readOnly || pending) return;
    setNotice('');
    setPending(true);
    try {
      const result = running
        ? await api.POST('/api/autoconversa/start', {
            body: {
              modelo: value.model.trim() || 'llama3',
              intervalo: value.interval || 30,
              pausa: value.pause || 5,
            },
          })
        : await api.POST('/api/autoconversa/stop');
      if (!result.data?.ok) {
        setNotice(result.error?.error || t('Não foi possível consultar os dados.'));
        return;
      }
      setJob((before) => ({
        ...before,
        running,
        interrupted: running ? false : before.interrupted,
      }));
      if (running) setMonitor(true);
    } catch {
      setNotice(t('Não foi possível consultar os dados.'));
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="ui-panel conversations" aria-labelledby="conversations-heading">
      <header className="ui-panel-header">
        <h2 id="conversations-heading">{t('🤖 Auto Conversa (Ollama)')}</h2>
        <span>
          {t(job.running ? '🟢 Rodando' : job.interrupted ? 'Interrompido' : '⚫ Parado')}
        </span>
      </header>
      <div className="ui-panel-body conversations-fields">
        <label className="conversations-row">
          <span>
            {t('Ativar automaticamente após o envio')}
            <small>
              {t('Quando o envio terminar, o agente sobe sozinho e fica monitorando respostas')}
            </small>
          </span>
          <input
            role="switch"
            type="checkbox"
            aria-label={t('Auto Conversa')}
            checked={value.active}
            disabled={readOnly}
            onChange={(event) => onChange({ ...value, active: event.currentTarget.checked })}
          />
        </label>
        <div className="conversations-controls">
          <label>
            {t('Modelo Ollama')}
            <Input
              value={value.model}
              onChange={(event) => onChange({ ...value, model: event.currentTarget.value })}
              placeholder="llama3, mistral, gemma2…"
            />
          </label>
          <label>
            {t('Intervalo de varredura')}
            <Input
              type="number"
              min={10}
              max={300}
              defaultValue={value.interval}
              onChange={(event) =>
                onChange({
                  ...value,
                  interval: Number.parseInt(event.currentTarget.value, 10) || 30,
                })
              }
            />
          </label>
          <label>
            {t('Pausa antes de responder')}
            <Input
              type="number"
              min={1}
              max={60}
              defaultValue={value.pause}
              onChange={(event) =>
                onChange({ ...value, pause: Number.parseInt(event.currentTarget.value, 10) || 5 })
              }
            />
          </label>
        </div>
        {notice && <p role="alert">{notice}</p>}
        <div className="conversations-actions">
          <Button
            disabled={readOnly || pending || job.running}
            onClick={() => void setRunning(true)}
          >
            {t('Iniciar agora')}
          </Button>
          <Button
            disabled={readOnly || pending || !job.running}
            onClick={() => void setRunning(false)}
          >
            {t('Parar')}
          </Button>
        </div>
        <ConversationDialogs locale={locale} readOnly={readOnly} />
        <div className="conversations-controls">
          {metrics.map(([key, label]) => (
            <div key={key}>
              <strong>{job.counts[key] ?? 0}</strong> {t(label)}
            </div>
          ))}
        </div>
        <div>
          <header className="conversations-row">
            <h3>{t('Log Auto Conversa')}</h3>
            <Button onClick={() => setJob((before) => ({ ...before, activity: [] }))}>
              {t('Limpar')}
            </Button>
          </header>
          <div className="conversations-log" role="log" ref={activityLog}>
            {job.activity.length ? (
              job.activity.map(({ ts, msg, level }, index) => (
                <div key={`${ts}-${index}`} data-level={level}>
                  <time>{ts}</time> {msg}
                </div>
              ))
            ) : (
              <p>
                {t(
                  'Aguardando — configure e clique em Iniciar agora, ou ative o toggle para subir após o envio.',
                )}
              </p>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
