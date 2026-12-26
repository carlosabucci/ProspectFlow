import boundaries from 'eslint-plugin-boundaries';
import tseslint from 'typescript-eslint';

const tsFiles = ['packages/**/*.{ts,tsx}', 'apps/web/**/*.{ts,tsx}'];
const sourceFiles = ['packages/**/src/**/*.{ts,tsx,js}', 'apps/web/src/**/*.{ts,tsx,js}'];
const feature = (type) => ({ type, pattern: `packages/features/${type}` });
const features = [
  'crm',
  'events',
  'workbooks',
  'catalog',
  'report',
  'outreach',
  'conversations',
  'enrichment',
  'prospecting',
];
const allow = (fromType, toTypes) => ({
  from: { element: { type: fromType } },
  allow: toTypes.map((type) => ({ to: { element: { type } } })),
});

export default [
  { ignores: ['**/dist/**', '**/storybook-static/**', '**/node_modules/**'] },
  ...tseslint.configs.recommended.map((config) => ({ ...config, files: tsFiles })),
  {
    files: sourceFiles,
    plugins: { boundaries },
    settings: {
      'import/resolver': {
        typescript: {
          noWarnOnMultipleProjects: true,
          project: ['apps/web/tsconfig.json', 'packages/**/tsconfig.json'],
        },
        node: true,
      },
      'boundaries/elements': [
        { type: 'app', pattern: 'apps/web' },
        { type: 'ui-kit', pattern: 'packages/ui-kit' },
        { type: 'i18n', pattern: 'packages/i18n' },
        { type: 'api-client', pattern: 'packages/api-client' },
        { type: 'contracts', pattern: 'packages/contracts' },
        ...features.map(feature),
      ],
    },
    rules: {
      'boundaries/dependencies': [
        'error',
        {
          default: 'disallow',
          checkUnknownLocals: true,
          policies: [
            allow('app', ['app', 'ui-kit', 'i18n', 'api-client', ...features]),
            allow('ui-kit', ['ui-kit']),
            allow('i18n', ['i18n']),
            allow('api-client', ['api-client', 'contracts']),
            allow('contracts', ['contracts']),
            ...features.map((type) => allow(type, [type, 'ui-kit', 'i18n', 'api-client'])),
          ],
        },
      ],
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              group: ['@prospectflow/*/src/**', '**/packages/**/src/**'],
              message: 'Use the public workspace package entrypoint.',
            },
          ],
        },
      ],
    },
  },
];
