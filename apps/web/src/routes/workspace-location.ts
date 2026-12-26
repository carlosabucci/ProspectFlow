export const crmSections = [
  ['funil', 'Funil', 'pipeline'],
  ['planilhas', 'Planilhas', 'table'],
  ['central', 'Central de Leads', 'catalog'],
  ['relatorio', 'Relatório de envios', 'report'],
] as const;

type CrmSection = (typeof crmSections)[number][0];
export type WorkspaceLocation =
  { area: 'dashboard' | 'enviar' } | { area: 'crm'; section: CrmSection };

export function workspaceLocation(path: string, params: URLSearchParams): WorkspaceLocation | null {
  if (path === '/central') return { area: 'crm', section: 'central' };
  if (path === '/relatorio') return { area: 'crm', section: 'relatorio' };
  if (path !== '/') return null;
  switch (params.get('tab')) {
    case 'planilhas':
      return { area: 'crm', section: 'planilhas' };
    case 'enviar':
      return { area: 'enviar' };
    case 'crm': {
      const section = crmSections.find(([id]) => id === params.get('section'))?.[0] ?? 'funil';
      return { area: 'crm', section };
    }
    default:
      return { area: 'dashboard' };
  }
}
