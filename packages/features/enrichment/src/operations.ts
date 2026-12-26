import { api } from '@prospectflow/api-client';
import type { TranslationKey } from '@prospectflow/i18n';

export type Operation = {
  id: string;
  title: TranslationKey;
  action: TranslationKey;
  initial: TranslationKey;
  missing: TranslationKey;
  pending: TranslationKey;
  input: { label: TranslationKey; sample?: string; mode?: 'tel' | 'url' | 'numeric' };
  extra?: TranslationKey;
  run: (value: string, extra: string) => Promise<{ data?: unknown; error?: unknown }>;
};

export const operations: readonly Operation[] = [
  {
    id: 'Site',
    title: 'Analisador de Site',
    action: 'Analisar',
    initial: 'Aguardando URL...',
    missing: 'Informe a URL do site.',
    pending: 'Analisando...',
    input: { label: 'URL do site', sample: 'https://exemplo.com.br', mode: 'url' },
    run: (url) => api.POST('/api/enrich/site', { body: { url } }),
  },
  {
    id: 'SEO',
    title: 'Analise SEO',
    action: 'Analisar SEO',
    initial: 'Aguardando URL...',
    missing: 'Informe a URL.',
    pending: 'Analisando SEO...',
    input: { label: 'URL para analisar SEO', sample: 'https://exemplo.com.br', mode: 'url' },
    run: (url) => api.POST('/api/enrich/seo', { body: { url } }),
  },
  {
    id: 'Telefone',
    title: 'Buscar Telefone',
    action: 'Buscar',
    initial: 'Aguardando numero...',
    missing: 'Informe o telefone.',
    pending: 'Buscando...',
    input: { label: 'Telefone', sample: '(11) 99999-9999', mode: 'tel' },
    // Keep the original form field until a separate change is approved.
    run: (telefone) => api.POST('/api/enrich/telefone', { body: { telefone } }),
  },
  {
    id: 'CNPJ',
    title: 'Buscar CNPJ',
    action: 'Consultar',
    initial: 'Aguardando CNPJ...',
    missing: 'Informe o CNPJ.',
    pending: 'Consultando...',
    input: { label: 'CNPJ', sample: '00.000.000/0001-00', mode: 'numeric' },
    run: (cnpj) => api.POST('/api/enrich/cnpj', { body: { cnpj } }),
  },
  {
    id: 'Redes',
    title: 'Redes Sociais',
    action: 'Buscar',
    initial: 'Aguardando...',
    missing: 'Informe o nome da empresa.',
    pending: 'Buscando redes...',
    input: { label: 'Nome da empresa' },
    extra: 'Site (opcional)',
    run: (nome, site) => api.POST('/api/enrich/redes', { body: { nome, site } }),
  },
  {
    id: 'Emails',
    title: 'Extrator de Emails',
    action: 'Extrair',
    initial: 'Aguardando dominio...',
    missing: 'Informe o domínio.',
    pending: 'Buscando emails...',
    input: { label: 'Domínio para buscar emails', sample: 'exemplo.com.br', mode: 'url' },
    // Keep the original form field until a separate change is approved.
    run: (dominio) => api.POST('/api/enrich/emails', { body: { dominio } }),
  },
];
