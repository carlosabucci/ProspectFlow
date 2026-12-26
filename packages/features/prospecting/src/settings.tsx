import { useEffect, useState } from 'react';
import type { ReactNode, RefObject } from 'react';
import { api } from '@prospectflow/api-client';
import type { components, operations } from '@prospectflow/api-client';
import { translate } from '@prospectflow/i18n';
import type { Locale, TranslationKey } from '@prospectflow/i18n';
import { Button, Input, Select } from '@prospectflow/ui-kit';
import { recommendation } from './prices.ts';

type Data = operations['get_data']['responses'][200]['content']['application/json'];
export type Search = components['schemas']['ProspectingSearch'];
type Mode = 'brasil' | 'gringa';
type Priority = 'Alta' | 'Média' | 'Baixa';
const priorityOptions: ReadonlyArray<[Priority, TranslationKey]> = [
  ['Alta', '🔴 Alta'],
  ['Média', '🟡 Média'],
  ['Baixa', '🟢 Baixa'],
];
const noOptions: Record<string, string[]> = {};
const noItems: string[] = [];
const defaultSearch: Search = {
  cidades: [],
  nichos: [],
  max_leads: 30,
  auto_save: 5,
  cnpj: true,
  gerar_email: false,
  moeda: 'BRL',
  precos: {},
  retype: false,
  retype_prioridades: ['Alta'],
};

function Section({ label, children }: { label: string; children: ReactNode }) {
  return (
    <details open className="prospecting-setting">
      <summary>{label}</summary>
      <div>{children}</div>
    </details>
  );
}

function Choices({
  groups,
  selection,
  filter,
  showGroups,
  setFilter,
  setSelected,
  title,
  locale,
}: {
  groups: Record<string, string[]>;
  selection: string[];
  filter: string;
  showGroups?: boolean;
  setFilter: (value: string) => void;
  setSelected: (value: string[]) => void;
  title: TranslationKey;
  locale: Locale;
}) {
  const t = (key: TranslationKey) => translate(locale, key);
  const query = filter.toLowerCase();
  const matches = new Map(
    Object.entries(groups).map(([name, items]) => [
      name,
      items.filter((item) => item.toLowerCase().includes(query)),
    ]),
  );
  const selectable = [...matches.values()].flat();
  return (
    <>
      <Input
        type="search"
        aria-label={t(title)}
        placeholder={t(title)}
        value={filter}
        onChange={(event) => {
          setFilter(event.currentTarget.value);
          setSelected([]);
        }}
      />
      <div className="prospecting-choices">
        {[...matches.entries()].map(
          ([name, group]) =>
            group.length > 0 && (
              <div key={name}>
                {showGroups && <p>{name}</p>}
                {group.map((item) => (
                  <label key={item}>
                    <input
                      type="checkbox"
                      checked={selection.includes(item)}
                      onChange={(event) =>
                        setSelected(
                          event.currentTarget.checked
                            ? selectable.filter(
                                (value) => value === item || selection.includes(value),
                              )
                            : selection.filter((value) => value !== item),
                        )
                      }
                    />
                    {item}
                  </label>
                ))}
              </div>
            ),
        )}
      </div>
      <div className="prospecting-actions">
        <Button onClick={() => setSelected(selectable)}>{t('Selecionar todas')}</Button>
        <Button onClick={() => setSelected([])}>{t('Limpar')}</Button>
      </div>
      <small>{t('Selecionados: {count}').replace('{count}', String(selection.length))}</small>
    </>
  );
}

function Option({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <label className="prospecting-field">
      <span>
        {label}
        <small>{hint}</small>
      </span>
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(event) => onChange(event.currentTarget.checked)}
      />
    </label>
  );
}

export function Settings({
  locale,
  settingsRef,
  open,
  setOpen,
  onSearch,
}: {
  locale: Locale;
  settingsRef: RefObject<HTMLDetailsElement | null>;
  open: boolean;
  setOpen: (value: boolean) => void;
  onSearch: (search: Search) => void;
}) {
  const t = (key: TranslationKey) => translate(locale, key);
  const [data, setData] = useState<Data>();
  const [state, setState] = useState('PR');
  const [mode, setMode] = useState<Mode>('brasil');
  const [search, setSearch] = useState<Search>(defaultSearch);
  const [cities, setCities] = useState<string[]>(noItems);
  const [cityFilter, setCityFilter] = useState('');
  const [nicheFilter, setNicheFilter] = useState('');
  const [prices, setPrices] = useState<Record<string, string>>({});
  const [error, setError] = useState(false);
  const [citiesError, setCitiesError] = useState(false);
  const update = <Key extends keyof Search>(field: Key, value: Search[Key]) =>
    setSearch((before) => ({ ...before, [field]: value }));
  const states = mode === 'brasil' ? (data?.states_br ?? noItems) : (data?.states_us ?? noItems);
  const niches =
    mode === 'brasil' ? (data?.nichos_br ?? noOptions) : (data?.nichos_us ?? noOptions);
  const currency = search.moeda ?? 'BRL';

  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/data', { signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        if (data) setData(data);
        else setError(true);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void api
      .GET('/api/cities', {
        params: { query: { modo: mode, estado: state } },
        signal: controller.signal,
      })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        if (data) {
          setCities(data.cities);
          setCitiesError(false);
        } else setCitiesError(true);
      })
      .catch(() => {
        if (!controller.signal.aborted) setCitiesError(true);
      });
    return () => controller.abort();
  }, [mode, state]);

  useEffect(() => {
    const precos = Object.fromEntries(
      search.nichos.map((niche) => [
        niche,
        Number.parseInt(prices[niche] ?? '', 10) || recommendation(niche, currency),
      ]),
    );
    onSearch({ ...search, precos });
  }, [search, prices, currency, onSearch]);

  function selectMode(next: Mode) {
    setState((next === 'brasil' ? data?.states_br : data?.states_us)?.[0] ?? '');
    setMode(next);
    setCities([]);
    setPrices({});
    setSearch((before) => ({
      ...before,
      cidades: [],
      nichos: [],
      cnpj: next === 'brasil' && before.cnpj,
    }));
  }

  function selectNiches(nichos: string[]) {
    setPrices((before) =>
      Object.fromEntries(
        nichos.map((niche) => [niche, before[niche] ?? String(recommendation(niche, currency))]),
      ),
    );
    update('nichos', nichos);
  }

  function switchPriority(value: Priority) {
    const chosen = search.retype_prioridades ?? ['Alta'];
    if (!chosen.includes(value)) update('retype_prioridades', [...chosen, value]);
    else if (chosen.length > 1)
      update(
        'retype_prioridades',
        chosen.filter((priority) => priority !== value),
      );
  }

  return (
    <details
      className="ui-panel prospecting-settings"
      id="prospecting-settings"
      ref={settingsRef}
      open={open}
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="ui-panel-header">{t('Configurar busca')}</summary>
      <div className="ui-panel-body prospecting-controls">
        {(error || citiesError) && <p role="alert">{t('Não foi possível consultar os dados.')}</p>}
        <Section label={t('Modo')}>
          <div className="prospecting-actions">
            <Button aria-pressed={mode === 'brasil'} onClick={() => selectMode('brasil')}>
              {t('Brasil')}
            </Button>
            <Button aria-pressed={mode === 'gringa'} onClick={() => selectMode('gringa')}>
              {t('EUA')}
            </Button>
          </div>
        </Section>
        <Section label={t('Estado')}>
          <Select
            aria-label={t('Estado')}
            value={state}
            onChange={(event) => {
              setState(event.currentTarget.value);
              setCities([]);
              update('cidades', []);
            }}
          >
            {states.map((code) => (
              <option value={code} key={code}>
                {code}
              </option>
            ))}
          </Select>
        </Section>
        <Section label={t('Cidades')}>
          <Choices
            groups={{ cities }}
            selection={search.cidades}
            filter={cityFilter}
            setFilter={setCityFilter}
            setSelected={(value) => update('cidades', value)}
            title="Buscar cidade..."
            locale={locale}
          />
        </Section>
        <Section label={t('Nichos')}>
          <Choices
            groups={niches}
            selection={search.nichos}
            filter={nicheFilter}
            setFilter={setNicheFilter}
            setSelected={selectNiches}
            title="Buscar nicho..."
            locale={locale}
            showGroups
          />
        </Section>
        <Section label={t('Parametros')}>
          <label className="prospecting-field">
            <span>
              {t('Max leads por cidade')}
              <small>{t('Resultados do Maps')}</small>
            </span>
            <Input
              type="number"
              defaultValue={30}
              min={5}
              max={200}
              aria-label={t('Máximo de leads por busca')}
              onChange={(event) =>
                update('max_leads', Number.parseInt(event.currentTarget.value, 10) || 30)
              }
            />
          </label>
          <label className="prospecting-field">
            <span>
              {t('Auto-save a cada N')}
              <small>{t('Salva planilha parcial')}</small>
            </span>
            <Input
              type="number"
              defaultValue={5}
              min={1}
              max={50}
              aria-label={t('Salvar a cada quantidade de leads')}
              onChange={(event) =>
                update('auto_save', Number.parseInt(event.currentTarget.value, 10) || 5)
              }
            />
          </label>
          <Option
            label={t('Buscar CNPJ')}
            hint={t('Mais lento, apenas Brasil')}
            checked={!!search.cnpj}
            onChange={(value) => update('cnpj', value)}
          />
          <Option
            label={t('Gerar emails automaticamente')}
            hint={t('Executa passo 2 apos scraping')}
            checked={!!search.gerar_email}
            onChange={(value) => update('gerar_email', value)}
          />
          <Option
            label={t('🎯 Retype')}
            hint={t('Salvar somente leads de uma prioridade')}
            checked={!!search.retype}
            onChange={(value) => update('retype', value)}
          />
          {search.retype && (
            <div className="prospecting-actions" role="group" aria-label={t('Manter apenas')}>
              {priorityOptions.map(([key, label]) => (
                <Button
                  key={key}
                  aria-pressed={search.retype_prioridades?.includes(key)}
                  onClick={() => switchPriority(key)}
                >
                  {t(label)}
                </Button>
              ))}
            </div>
          )}
          <div className="prospecting-actions" role="group" aria-label={t('Moeda dos precos')}>
            <Button aria-pressed={currency === 'BRL'} onClick={() => update('moeda', 'BRL')}>
              {t('R$ Real')}
            </Button>
            <Button aria-pressed={currency === 'USD'} onClick={() => update('moeda', 'USD')}>
              {t('$ Dolar')}
            </Button>
          </div>
        </Section>
        <Section label={t('Precos por Nicho')}>
          {search.nichos.length === 0 && <p>{t('Selecione nichos para configurar precos.')}</p>}
          {search.nichos.map((niche) => (
            <label className="prospecting-field" key={niche}>
              <span>
                {niche}
                <small>
                  {currency === 'BRL' ? 'R$' : '$'}
                  {recommendation(niche, currency)}
                </small>
              </span>
              <Input
                type="number"
                aria-label={niche}
                min={0}
                value={prices[niche] ?? ''}
                onChange={(event) => {
                  const value = event.currentTarget.value;
                  setPrices((before) => ({ ...before, [niche]: value }));
                }}
              />
            </label>
          ))}
        </Section>
      </div>
    </details>
  );
}
