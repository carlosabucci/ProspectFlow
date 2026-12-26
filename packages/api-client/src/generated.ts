// Generated from packages/contracts/openapi.yaml. Do not edit by hand.
export interface components {
  schemas: {
    Error: { error: string };
    CatalogLead: {
      nome: string;
      nicho: string;
      cidade: string;
      prio: string;
      email: string;
      wpp: string;
      tipo_tel: string;
      wa_stat: string;
      status: string;
      enviado: boolean;
      arquivo: string;
    };
    CatalogPage: {
      leads: Array<components['schemas']['CatalogLead']>;
      total: number;
      page: number;
      per: number;
      pages: number;
    };
    CatalogFacets: { nichos: Array<string>; cidades: Array<string>; prioridades: Array<string> };
    LogEntry: { ts: string; level: string; msg: string };
    OutreachReport: {
      running: boolean;
      stats: { whatsapp: number; emails: number; errors: number; total: number };
      progress: { [key: string]: unknown };
      rate: { [key: string]: unknown };
      logs: Array<components['schemas']['LogEntry']>;
      ts: string;
    };
    WorkbookSummary: {
      name: string;
      nicho: string;
      cidade: string;
      size: string;
      date: string;
      rows: number | string;
    };
    WorkbookPreview: { headers: Array<unknown>; rows: Array<Array<string>>; total: number };
    CrmLead: {
      id: string;
      nome: string;
      nicho: string;
      cidade: string;
      wpp: string;
      email: string;
      site: string;
      prioridade: string;
      arquivo: string;
      status: string;
      notas: string;
      ultima_atualizacao: string;
    };
    CrmUpdate: { id: string; status?: string; notas?: string };
    ProspectingStats: {
      total: number;
      wpp: number;
      cnpj: number;
      email: number;
      insta: number;
      sem_site: number;
      social: number;
      site: number;
    };
    ProspectingProgress: { current?: number; total?: number; percent?: number; label?: string };
    ProspectingSearch: {
      cidades: Array<string>;
      nichos: Array<string>;
      max_leads?: number;
      auto_save?: number;
      cnpj?: boolean;
      gerar_email?: boolean;
      moeda?: string;
      precos?: { [key: string]: number };
      retype?: boolean;
      retype_prioridades?: Array<string>;
    };
    OutreachFile: { name: string; path: string; dir: string };
    OutreachStats: { total: number; emails: number; whatsapp: number; errors: number };
    OutreachTemplates: { email_subject?: string; email_body?: string; wpp_body?: string };
    OutreachStart: {
      files: Array<string>;
      channels: Array<string>;
      project?: string;
      priorities?: Array<string>;
      max_sends?: number;
      templates?: components['schemas']['OutreachTemplates'];
      auto_conversa?: boolean;
      ac_modelo?: string;
      ac_intervalo?: number;
      ac_pausa?: number;
      limite_diario?: number;
      delay_min?: number;
      delay_max?: number;
      pausa_a_cada?: number;
      pausa_duracao?: number;
      nichos_filtro?: Array<string>;
      cidades_filtro?: Array<string>;
      ac_ollama_url?: string;
    };
    ConversationConfiguration: {
      nome_agente?: string;
      empresa?: string;
      objetivo?: string;
      regras_extras?: string;
      servicos?: string;
      system_prompt_custom?: string;
    };
    ConversationStats: { respondidos: number; bots_ignorados: number; sem_interesse: number };
    ConversationHistoryEntry: {
      nome?: string;
      nicho?: string;
      cidade?: string;
      numero?: string;
      status?: string;
      ultima_ts?: string;
      ultima_de?: string;
      ultima_msg?: string;
      total_eles?: number;
      total_nos?: number;
    };
  };
}
export interface operations {
  index: {
    parameters: { query?: { lang?: string; tab?: string; section?: string } };
    responses: {
      200: { content: { 'text/html': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  autoconversa_config: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': components['schemas']['ConversationConfiguration'] } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  autoconversa_config_post: {
    parameters: { query?: never; path?: never };
    requestBody?: {
      content: { 'application/json': components['schemas']['ConversationConfiguration'] };
    };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  autoconversa_historico: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            total: number;
            conversas: Array<components['schemas']['ConversationHistoryEntry']>;
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  autoconversa_start: {
    parameters: { query?: never; path?: never };
    requestBody?: {
      content: {
        'application/json': {
          modelo?: string;
          intervalo?: number;
          pausa?: number;
          ollama_url?: string;
        };
      };
    };
    responses: {
      200: { content: { 'application/json': { ok: boolean; modelo: string; intervalo: number } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  autoconversa_status: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            running: boolean;
            modelo: string;
            intervalo: number;
            stats: components['schemas']['ConversationStats'];
            interrupted?: boolean;
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  autoconversa_stop: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  autoconversa_stream: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'text/event-stream': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  captcha_resolvido: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  captcha_status: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  get_cities: {
    parameters: { query?: { modo?: string; estado?: string } };
    responses: {
      200: { content: { 'application/json': { cities: Array<string> } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  crm_get: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            leads: Array<components['schemas']['CrmLead']>;
            kanban: { [key: string]: Array<components['schemas']['CrmLead']> };
            total: number;
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  crm_update_status: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': components['schemas']['CrmUpdate'] } };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  get_data: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            states_br: Array<string>;
            states_us: Array<string>;
            nichos_br: { [key: string]: Array<string> };
            nichos_us: { [key: string]: Array<string> };
            precos: { [key: string]: number };
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  enrich_cnpj_route: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { cnpj?: string } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  enrich_completo: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { [key: string]: unknown } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  enrich_emails: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { url?: string; dominio?: string } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  enrich_redes: {
    parameters: { query?: never; path?: never };
    requestBody?: {
      content: { 'application/json': { nome?: string; site?: string; cidade?: string } };
    };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  enrich_score: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { [key: string]: unknown } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  enrich_seo: {
    parameters: { query?: never; path?: never };
    requestBody?: {
      content: { 'application/json': { url?: string; nome?: string; nicho?: string } };
    };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  enrich_site: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { url?: string } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  enrich_telefone: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': { numero?: string; telefone?: string } } };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { erro: string } } };
    };
  };
  list_leads: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: { 'application/json': { files: Array<components['schemas']['WorkbookSummary']> } };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  leads_central: {
    parameters: {
      query?: {
        nicho?: string;
        cidade?: string;
        prio?: string;
        status?: string;
        tipo_tel?: string;
        page?: number;
        per?: number;
      };
    };
    responses: {
      200: { content: { 'application/json': components['schemas']['CatalogPage'] } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  download_lead: {
    parameters: { path: { filename: string } };
    responses: {
      200: {
        content: { 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': Blob };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  leads_filtros: {
    parameters: { query?: { arquivo?: Array<string> } };
    responses: {
      200: { content: { 'application/json': components['schemas']['CatalogFacets'] } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  leads_historico: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { [key: string]: unknown } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  preview_lead: {
    parameters: { path: { filename: string } };
    responses: {
      200: { content: { 'application/json': components['schemas']['WorkbookPreview'] } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  send_files: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: { 'application/json': { files: Array<components['schemas']['OutreachFile']> } };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  send_relatorio_json: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': components['schemas']['OutreachReport'] } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  send_start: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': components['schemas']['OutreachStart'] } };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  send_status: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            running: boolean;
            stats: components['schemas']['OutreachStats'];
            progress: components['schemas']['ProspectingProgress'];
            interrupted?: boolean;
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  send_stop: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  send_stream: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'text/event-stream': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  start: {
    parameters: { query?: never; path?: never };
    requestBody?: { content: { 'application/json': components['schemas']['ProspectingSearch'] } };
    responses: {
      200: { content: { 'application/json': { ok: boolean; total: number } } };
      default: { content: { 'application/json': components['schemas']['Error'] } };
    };
  };
  status: {
    parameters: { query?: never; path?: never };
    responses: {
      200: {
        content: {
          'application/json': {
            running: boolean;
            stats: components['schemas']['ProspectingStats'];
            progress: components['schemas']['ProspectingProgress'];
            interrupted?: boolean;
          };
        };
      };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  stop: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'application/json': { ok: boolean } } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  stream: {
    parameters: { query?: never; path?: never };
    responses: {
      200: { content: { 'text/event-stream': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  central_leads: {
    parameters: { query?: { lang?: string } };
    responses: {
      200: { content: { 'text/html': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
  relatorio_mobile: {
    parameters: { query?: { lang?: string } };
    responses: {
      200: { content: { 'text/html': string } };
      default: { content: { 'application/json': { [key: string]: unknown } } };
    };
  };
}
export interface paths {
  '/': { get: operations['index'] };
  '/api/autoconversa/config': {
    get: operations['autoconversa_config'];
    post: operations['autoconversa_config_post'];
  };
  '/api/autoconversa/historico': { get: operations['autoconversa_historico'] };
  '/api/autoconversa/start': { post: operations['autoconversa_start'] };
  '/api/autoconversa/status': { get: operations['autoconversa_status'] };
  '/api/autoconversa/stop': { post: operations['autoconversa_stop'] };
  '/api/autoconversa/stream': { get: operations['autoconversa_stream'] };
  '/api/captcha/resolvido': { post: operations['captcha_resolvido'] };
  '/api/captcha/status': { get: operations['captcha_status'] };
  '/api/cities': { get: operations['get_cities'] };
  '/api/crm': { get: operations['crm_get'] };
  '/api/crm/status': { patch: operations['crm_update_status'] };
  '/api/data': { get: operations['get_data'] };
  '/api/enrich/cnpj': { post: operations['enrich_cnpj_route'] };
  '/api/enrich/completo': { post: operations['enrich_completo'] };
  '/api/enrich/emails': { post: operations['enrich_emails'] };
  '/api/enrich/redes': { post: operations['enrich_redes'] };
  '/api/enrich/score': { post: operations['enrich_score'] };
  '/api/enrich/seo': { post: operations['enrich_seo'] };
  '/api/enrich/site': { post: operations['enrich_site'] };
  '/api/enrich/telefone': { post: operations['enrich_telefone'] };
  '/api/leads': { get: operations['list_leads'] };
  '/api/leads/central': { get: operations['leads_central'] };
  '/api/leads/download/{filename}': { get: operations['download_lead'] };
  '/api/leads/filtros': { get: operations['leads_filtros'] };
  '/api/leads/historico': { get: operations['leads_historico'] };
  '/api/leads/preview/{filename}': { get: operations['preview_lead'] };
  '/api/send/files': { get: operations['send_files'] };
  '/api/send/relatorio': { get: operations['send_relatorio_json'] };
  '/api/send/start': { post: operations['send_start'] };
  '/api/send/status': { get: operations['send_status'] };
  '/api/send/stop': { post: operations['send_stop'] };
  '/api/send/stream': { get: operations['send_stream'] };
  '/api/start': { post: operations['start'] };
  '/api/status': { get: operations['status'] };
  '/api/stop': { post: operations['stop'] };
  '/api/stream': { get: operations['stream'] };
  '/central': { get: operations['central_leads'] };
  '/relatorio': { get: operations['relatorio_mobile'] };
}
