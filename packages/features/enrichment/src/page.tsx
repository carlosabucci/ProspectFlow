import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Button, Input, PageHeader } from '@prospectflow/ui-kit';
import { translate } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { operations } from './operations.ts';
import type { Operation } from './operations.ts';
import './styles.css';

type Result = { message: TranslationKey; body?: never } | { message?: never; body: unknown };

function Lookup({
  operation,
  locale,
  readOnly,
}: {
  operation: Operation;
  locale: Locale;
  readOnly: boolean;
}) {
  const { id, input } = operation;
  const [result, setResult] = useState<Result>({ message: operation.initial });
  const [pending, setPending] = useState(false);
  const primary = useRef<HTMLInputElement>(null);
  const extra = useRef<HTMLInputElement>(null);
  const t = (key: TranslationKey) => translate(locale, key);
  const titleId = `lookup-${id}`;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (readOnly || pending) return;
    const value = primary.current?.value.trim();
    if (!value) {
      setResult({ message: operation.missing });
      primary.current?.focus();
      return;
    }
    setResult({ message: operation.pending });
    setPending(true);
    try {
      const { data, error } = await operation.run(value, extra.current?.value.trim() ?? '');
      const body = data ?? error;
      if (body === undefined || typeof body === 'string') {
        setResult({ message: 'Não foi possível consultar os dados.' });
      } else {
        setResult({ body });
      }
    } catch {
      setResult({ message: 'Não foi possível consultar os dados.' });
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="enrichment-card" aria-labelledby={titleId}>
      <h2 id={titleId}>{t(operation.title)}</h2>
      <form className="enrichment-fields" onSubmit={submit}>
        <Input
          ref={primary}
          aria-label={t(input.label)}
          placeholder={input.sample ?? t(input.label)}
          inputMode={input.mode}
        />
        {operation.extra && (
          <Input
            ref={extra}
            aria-label={t(operation.extra)}
            placeholder={t(operation.extra)}
            inputMode="url"
          />
        )}
        <Button type="submit" disabled={readOnly || pending}>
          {t(operation.action)}
        </Button>
      </form>
      <div className="enrichment-output" role="status">
        {result.message ? t(result.message) : <pre>{JSON.stringify(result.body, null, 2)}</pre>}
      </div>
    </section>
  );
}

export function EnrichmentPage({ locale, readOnly }: { locale: Locale; readOnly: boolean }) {
  return (
    <>
      <PageHeader
        title={translate(locale, 'Enriquecimento de Leads')}
        subtitle={translate(locale, 'Verifique domínios e encontre dados de contato.')}
        titleId="enrichment-heading"
      />
      {readOnly && <p>{translate(locale, 'A demonstração não salva alterações')}</p>}
      <div className="enrichment-grid">
        {operations.map((operation) => (
          <Lookup key={operation.id} operation={operation} locale={locale} readOnly={readOnly} />
        ))}
      </div>
    </>
  );
}
