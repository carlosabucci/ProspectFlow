import { useEffect, useRef, useState } from 'react';
import { api, subscribeEvents } from '@prospectflow/api-client';
import type { components } from '@prospectflow/api-client';
import { translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { PageHeader } from '@prospectflow/ui-kit';
import './workbooks.css';

type File = components['schemas']['WorkbookSummary'];
type Preview = components['schemas']['WorkbookPreview'];

export function Workbooks({ locale, readOnly }: { locale: Locale; readOnly: boolean }) {
  const t = (source: string) => translateExisting(locale, source);
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState(false);
  const [version, setVersion] = useState(0);
  const [name, setName] = useState<string>();
  const [preview, setPreview] = useState<Preview>();
  const [previewError, setPreviewError] = useState('');
  const dialog = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (readOnly) return;
    return subscribeEvents('/api/stream', (message) => {
      if (
        message !== null &&
        typeof message === 'object' &&
        'type' in message &&
        message.type === 'file_added'
      )
        setVersion((current) => current + 1);
    });
  }, [readOnly]);
  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/leads', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        setError(!data);
        if (data) setFiles(data.files);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, [version]);
  useEffect(() => {
    if (!name) return;
    const controller = new AbortController();
    if (dialog.current && !dialog.current.open) dialog.current.showModal();
    void api
      .GET('/api/leads/preview/{filename}', {
        params: { path: { filename: name } },
        signal: controller.signal,
      })
      .then(({ data, error: problem }) => {
        if (controller.signal.aborted) return;
        if (data) setPreview(data);
        else
          setPreviewError(
            typeof problem?.error === 'string'
              ? problem.error
              : 'Não foi possível carregar os dados.',
          );
      })
      .catch(() => {
        if (!controller.signal.aborted) setPreviewError('Não foi possível carregar os dados.');
      });
    return () => controller.abort();
  }, [name]);
  return (
    <section className="workbook-panel" id="page-planilhas">
      <PageHeader
        title={t('Planilhas Geradas')}
        subtitle={t('As planilhas geradas ficam disponíveis para prévia ou download.')}
        titleId="files-heading"
        actions={
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setVersion((current) => current + 1)}
          >
            {t('Atualizar')}
          </button>
        }
      />
      {error && <p role="alert">{t('Não foi possível carregar os dados.')}</p>}
      <div id="filesContainer">
        {!files.length && !error && (
          <div className="empty-state">
            <h3>{t('Nenhuma planilha ainda')}</h3>
            <p>{t('Execute um scraping para gerar as primeiras planilhas.')}</p>
          </div>
        )}
        {files.map((file) => (
          <div className="file-card" key={file.name}>
            <span className="file-icon" aria-hidden="true">
              <svg
                width="22"
                height="22"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.6"
              >
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
                <path d="M14 2v6h6" />
              </svg>
            </span>
            <div className="file-info">
              <div className="file-name" title={file.name}>
                {file.name}
              </div>
              <div className="file-meta">
                <span>{file.date}</span>
                {file.nicho && <span>{file.nicho}</span>}
                {file.cidade && <span>{file.cidade}</span>}
                <span>{file.size}</span>
              </div>
            </div>
            <span className="file-badge badge-leads">{file.rows} leads</span>
            <div className="file-actions">
              <button
                type="button"
                className="btn-icon"
                title={t('Visualizar')}
                aria-label={t('Visualizar')}
                onClick={(event) => {
                  trigger.current = event.currentTarget;
                  setPreview(undefined);
                  setPreviewError('');
                  setName(file.name);
                }}
              >
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  aria-hidden="true"
                >
                  <path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12Z" />
                  <circle cx="12" cy="12" r="2.5" />
                </svg>
              </button>
              <a
                className="btn-icon download"
                title={t('Baixar')}
                aria-label={t('Baixar')}
                href={`/api/leads/download/${encodeURIComponent(file.name)}`}
              >
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  aria-hidden="true"
                >
                  <path d="M12 3v12m-4-4 4 4 4-4M4 16v5h16v-5" />
                </svg>
              </a>
            </div>
          </div>
        ))}
      </div>
      <dialog
        ref={dialog}
        className="modal-backdrop"
        id="previewModal"
        aria-labelledby="modalTitle"
        onClick={(event) => {
          if (event.target === event.currentTarget) dialog.current?.close();
        }}
        onClose={() => {
          setName(undefined);
          trigger.current?.focus();
        }}
      >
        <div className="modal">
          <header className="modal-header">
            <div>
              <div className="modal-title" id="modalTitle">
                {name || t('Planilha')}
              </div>
              <div className="modal-sub" id="modalSub">
                {preview ? `${preview.total} leads` : ''}
              </div>
            </div>
            <button
              className="btn-close"
              aria-label={t('Fechar')}
              type="button"
              onClick={() => dialog.current?.close()}
            >
              ×
            </button>
          </header>
          <div className="modal-body">
            <div
              className="table-wrap"
              id="modalTable"
              role="region"
              aria-labelledby="modalTitle"
              tabIndex={0}
            >
              {previewError ? (
                <p role="alert">{t(previewError)}</p>
              ) : preview ? (
                <table>
                  <thead>
                    <tr>
                      {preview.headers.slice(0, 14).map((key, index) => (
                        <th scope="col" key={index}>
                          {t(String(key ?? ''))}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.rows.map((row, index) => (
                      <tr key={index}>
                        {preview.headers.slice(0, 14).map((_, col) => {
                          const value = row[col] || '';
                          return (
                            <td key={col} title={value}>
                              {value.length > 60 ? `${value.slice(0, 57)}...` : value}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p>{t('Carregando...')}</p>
              )}
            </div>
          </div>
        </div>
      </dialog>
    </section>
  );
}
