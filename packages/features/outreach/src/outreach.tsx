import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { api, emptyJob, readJobEvent, subscribeEvents } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { translate } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { Button, Input, PageHeader } from '@prospectflow/ui-kit';
import './outreach.css';

type Config = { active: boolean; model: string; interval: number; pause: number };
type File = components['schemas']['OutreachFile'];
type Payload = components['schemas']['OutreachStart'];
const channels = [
  ['email', 'Email', 'Email (Gmail)', 'Requer credentials.json OAuth'],
  ['whatsapp', 'WhatsApp', 'WhatsApp (Web)', 'Requer pip install pywhatkit + WA Web aberto'],
] as const;
const priorities = ['Alta', 'Media', 'Baixa'] as const;
const projects = ['xiiter', 'inserth', 'both'] as const;
const metrics = [
  ['total', 'Processados'],
  ['emails', 'Email'],
  ['whatsapp', 'WhatsApp'],
  ['errors', 'Erros'],
] as const;
const statKeys = metrics.map(([key]) => key);

export function Outreach({
  locale,
  readOnly,
  config,
  children,
}: {
  locale: Locale;
  readOnly: boolean;
  config: Config;
  children?: ReactNode;
}) {
  const t = (key: TranslationKey) => translate(locale, key);
  const [files, setFiles] = useState<File[]>([]);
  const [selected, selectFiles] = useState<string[]>([]);
  const [enabledChannels, setChannels] = useState<string[]>([]);
  const [enabledPriorities, setPriorities] = useState<string[]>(['Alta', 'Media']);
  const [project, setProject] = useState<(typeof projects)[number]>('xiiter');
  const [maxSends, setMaxSends] = useState(20);
  const [notice, setNotice] = useState('');
  const [version, setVersion] = useState(0);
  const [loading, setLoading] = useState(!readOnly);
  const [job, setJob] = useState(emptyJob<(typeof statKeys)[number]>);
  const [pending, setPending] = useState(false);
  const [stopping, setStopping] = useState(false);
  const subject = useRef<HTMLInputElement>(null);
  const emailBody = useRef<HTMLTextAreaElement>(null);
  const whatsappBody = useRef<HTMLTextAreaElement>(null);
  const log = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (readOnly) return;
    const controller = new AbortController();
    void api
      .GET('/api/send/files', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        setLoading(false);
        if (data) {
          setFiles(data.files);
          selectFiles(data.files.map((file) => file.path));
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [readOnly, version]);

  useEffect(() => {
    if (readOnly) return;
    return subscribeEvents('/api/send/stream', (message) => {
      setJob((before) => readJobEvent(before, message, statKeys, 400));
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
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [job.activity]);

  async function start() {
    if (pending || readOnly || job.running) return;
    const chosen = files.filter((file) => selected.includes(file.path)).map((file) => file.path);
    if (chosen.length === 0 || enabledChannels.length === 0 || enabledPriorities.length === 0) {
      setNotice(
        t(
          chosen.length === 0
            ? 'Selecione pelo menos uma planilha.'
            : enabledChannels.length === 0
              ? 'Ative pelo menos um canal (Email ou WhatsApp).'
              : 'Selecione pelo menos uma prioridade.',
        ),
      );
      return;
    }
    const body: Payload = {
      files: chosen,
      channels: channels.map(([key]) => key).filter((key) => enabledChannels.includes(key)),
      project,
      priorities: priorities.filter((key) => enabledPriorities.includes(key)),
      max_sends: maxSends,
      templates: {
        email_subject: subject.current?.value.trim() ?? '',
        email_body: emailBody.current?.value.trim() ?? '',
        wpp_body: whatsappBody.current?.value.trim() ?? '',
      },
      auto_conversa: config.active,
      ac_modelo: config.model.trim() || 'llama3',
      ac_intervalo: config.interval || 30,
      ac_pausa: config.pause || 5,
    };
    setNotice('');
    setPending(true);
    try {
      const { data, error } = await api.POST('/api/send/start', { body });
      if (data?.ok) setJob((before) => ({ ...before, running: true, interrupted: false }));
      else setNotice(error?.error || t('Não foi possível iniciar o envio.'));
    } catch {
      setNotice(t('Não foi possível confirmar se o envio iniciou.'));
    } finally {
      setPending(false);
    }
  }

  async function stop() {
    if (readOnly || stopping || !job.running) return;
    setStopping(true);
    try {
      const { response } = await api.POST('/api/send/stop');
      if (!response.ok) throw new Error('Stop request failed');
    } catch {
      setStopping(false);
      setNotice(t('Não foi possível consultar os dados.'));
    }
  }

  function reload() {
    setLoading(true);
    setVersion((before) => before + 1);
  }

  const clearLog = () => setJob((before) => ({ ...before, activity: [] }));
  const toggle = (
    set: (action: (before: string[]) => string[]) => void,
    name: string,
    checked: boolean,
  ) => set((before) => (checked ? [...before, name] : before.filter((value) => value !== name)));
  return (
    <div className="outreach-page">
      <PageHeader
        title={t('Envios')}
        subtitle={t('Configure seus canais e selecione as planilhas que deseja usar.')}
        titleId="outreach-heading"
      />
      <div className="ui-metric-grid">
        {metrics.map(([key, label]) => (
          <div className={`ui-metric${key === 'total' ? ' ui-metric-accent' : ''}`} key={key}>
            <p className="ui-metric-label">{t(label)}</p>
            <strong className="ui-metric-value">{job.counts[key] ?? 0}</strong>
          </div>
        ))}
      </div>
      {notice && <p role="alert">{notice}</p>}
      {job.interrupted && !job.running && <p role="status">{t('Interrompido')}</p>}
      <div className="outreach-actions">
        <Button disabled={readOnly || pending || job.running} onClick={() => void start()}>
          {t('Iniciar Envio')}
        </Button>
        <Button disabled={readOnly || stopping || !job.running} onClick={() => void stop()}>
          {t('Parar')}
        </Button>
        <Button disabled={readOnly || loading} onClick={reload}>
          {t('Atualizar planilhas')}
        </Button>
        <Button onClick={clearLog}>{t('Limpar log')}</Button>
      </div>
      <div className="outreach-grid">
        <section className="ui-panel">
          <h2 className="ui-panel-header">{t('Canais de Envio')}</h2>
          <div className="ui-panel-body outreach-controls">
            {channels.map(([key, label, heading, hint]) => (
              <label key={key} className="outreach-row">
                <span>
                  {t(heading)}
                  <small>{t(hint)}</small>
                </span>
                <input
                  type="checkbox"
                  role="switch"
                  aria-label={t(label)}
                  checked={enabledChannels.includes(key)}
                  onChange={(event) => toggle(setChannels, key, event.currentTarget.checked)}
                />
              </label>
            ))}
          </div>
        </section>
        <section className="ui-panel">
          <h2 className="ui-panel-header">{t('Projeto a Apresentar')}</h2>
          <div className="ui-panel-body outreach-controls">
            <div className="outreach-actions">
              {projects.map((key) => (
                <Button key={key} aria-pressed={project === key} onClick={() => setProject(key)}>
                  {key === 'both' ? t('Ambos') : key === 'xiiter' ? 'Xiiter' : 'Inserth'}
                </Button>
              ))}
            </div>
            <fieldset>
              <legend>{t('Prioridade dos Leads')}</legend>
              <div className="outreach-actions">
                {priorities.map((key) => (
                  <label key={key}>
                    <input
                      type="checkbox"
                      checked={enabledPriorities.includes(key)}
                      onChange={(event) => toggle(setPriorities, key, event.currentTarget.checked)}
                    />
                    {t(key)}
                  </label>
                ))}
              </div>
            </fieldset>
            <label className="outreach-row">
              <span>{t('Max. envios / execucao')}</span>
              <Input
                type="number"
                min={1}
                max={500}
                defaultValue={20}
                onChange={(event) =>
                  setMaxSends(Number.parseInt(event.currentTarget.value, 10) || 20)
                }
              />
            </label>
          </div>
        </section>
        <section className="ui-panel outreach-wide">
          <h2 className="ui-panel-header">{t('Planilhas para Enviar')}</h2>
          <div className="ui-panel-body outreach-controls">
            {loading ? (
              <p>{t('Carregando...')}</p>
            ) : files.length === 0 ? (
              <p>{t('Nenhuma planilha encontrada.')}</p>
            ) : (
              <div className="outreach-files">
                {files.map((file) => (
                  <label className="outreach-file" key={file.path}>
                    <input
                      type="checkbox"
                      checked={selected.includes(file.path)}
                      onChange={(event) =>
                        toggle(selectFiles, file.path, event.currentTarget.checked)
                      }
                    />
                    <span>{file.name}</span>
                    <small>{file.dir}</small>
                  </label>
                ))}
              </div>
            )}
            <div className="outreach-actions">
              <Button
                disabled={readOnly}
                onClick={() => selectFiles(files.map((file) => file.path))}
              >
                {t('Selecionar todas')}
              </Button>
              <Button disabled={readOnly} onClick={() => selectFiles([])}>
                {t('Limpar selecao')}
              </Button>
            </div>
          </div>
        </section>
        {children}
        <section className="ui-panel outreach-wide">
          <h2 className="ui-panel-header">{t('Templates de Mensagem')}</h2>
          <div className="ui-panel-body outreach-controls">
            <p>
              {t('Variaveis:')} <code>{'{nome} · {nicho} · {cidade} · {projeto} · {url}'}</code>{' '}
              {t('(deixe vazio para usar o padrao)')}
            </p>
            <label>
              {t('Assunto do Email')}
              <Input ref={subject} placeholder={t('Proposta digital para {nome}')} />
            </label>
            <label>
              {t('Corpo do Email')}
              <textarea ref={emailBody} rows={5} />
            </label>
            <label>
              {t('Mensagem WhatsApp')}
              <textarea ref={whatsappBody} rows={5} />
            </label>
          </div>
        </section>
        <section className="ui-panel outreach-wide">
          <header className="ui-panel-header">
            <h2>{t('Log de Envio')}</h2>
            <Button onClick={clearLog}>{t('Limpar')}</Button>
          </header>
          <div className="ui-panel-body outreach-log" ref={log} role="log">
            {job.activity.length ? (
              job.activity.map(({ ts, msg, level }, index) => (
                <div key={`${ts}-${index}`} data-level={level}>
                  <time>{ts}</time> {msg}
                </div>
              ))
            ) : (
              <p>{t('Pronto. Configure e clique em Iniciar Envio.')}</p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
