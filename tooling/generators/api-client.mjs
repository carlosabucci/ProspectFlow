import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import formatter from 'prettier';
const specURL = new URL('../../packages/contracts/openapi.yaml', import.meta.url);
const fixtureURL = new URL('../../apps/api/tests/contract/fixtures/routes.json', import.meta.url);
const generated = new URL('../../packages/api-client/src/generated.ts', import.meta.url);
const spec = JSON.parse(await readFile(specURL, 'utf8'));
const routes = JSON.parse(await readFile(fixtureURL, 'utf8'));
const automatic = new Set(['HEAD', 'OPTIONS']);
const normalize = (path) => path.replace(/<(?:\w+:)?(\w+)>/g, '{$1}');
const expected = routes
  .flatMap(({ path, methods, endpoint }) =>
    methods
      .filter((method) => !automatic.has(method))
      .map((method) => `${method} ${normalize(path)} ${endpoint}`),
  )
  .sort();
const actual = Object.entries(spec.paths)
  .flatMap(([path, methods]) =>
    Object.entries(methods).map(
      ([method, operation]) =>
        `${method.toUpperCase()} ${path} ${operation['x-flask-endpoint'] ?? operation.operationId}`,
    ),
  )
  .sort();
assert.deepEqual(actual, expected, 'OpenAPI operations must match the Flask route fixture');
const filename = fileURLToPath(generated);
const options = await formatter.resolveConfig(filename);
const prop = (key) => JSON.stringify(key);
function schema(value) {
  if (!value) return 'unknown';
  if (value.$ref) {
    const match = /^#\/components\/schemas\/(.+)$/.exec(value.$ref);
    assert.ok(match, `Unsupported reference: ${value.$ref}`);
    return `components['schemas'][${prop(match[1])}]`;
  }
  if (value.oneOf) return value.oneOf.map(schema).join(' | ');
  if (value.type === 'string' && value.format === 'binary') return 'Blob';
  if (value.type === 'integer' || value.type === 'number') return 'number';
  if (value.type === 'boolean' || value.type === 'string') return value.type;
  if (value.type === 'array') return `Array<${schema(value.items)}>`;
  if (value.type === 'object') {
    const properties = Object.entries(value.properties ?? {}).map(
      ([key, field]) =>
        `${prop(key)}${value.required?.includes(key) ? '' : '?'}: ${schema(field)};`,
    );
    if (value.additionalProperties)
      properties.push(
        `[key: string]: ${schema(value.additionalProperties === true ? null : value.additionalProperties)};`,
      );
    return properties.length ? `{ ${properties.join(' ')} }` : 'Record<string, unknown>';
  }
  assert.deepEqual(value, {}, 'Unrecognized schema shape; extend the generator explicitly');
  return 'unknown';
}
const contents = (content) =>
  `{ ${Object.entries(content)
    .map(([type, value]) => `${prop(type)}: ${schema(value.schema)};`)
    .join(' ')} }`;
function operation(op) {
  const params = [];
  for (const place of ['query', 'path']) {
    const fields = (op.parameters ?? []).filter((parameter) => parameter.in === place);
    if (fields.length)
      params.push(
        `${place}${fields.some((field) => field.required) ? '' : '?'}: { ${fields.map((field) => `${prop(field.name)}${field.required ? '' : '?'}: ${schema(field.schema)};`).join(' ')} };`,
      );
  }
  const body = op.requestBody
    ? `requestBody${op.requestBody.required ? '' : '?'}: { content: ${contents(op.requestBody.content)} };`
    : '';
  const responses = Object.entries(op.responses)
    .map(([status, response]) => `${status}: { content: ${contents(response.content)} };`)
    .join(' ');
  return `{ parameters: { ${params.join(' ') || 'query?: never; path?: never;'} }; ${body} responses: { ${responses} }; }`;
}
const typeSource = `// Generated from packages/contracts/openapi.yaml. Do not edit by hand.
export interface components { schemas: { ${Object.entries(spec.components.schemas)
  .map(([name, val]) => `${prop(name)}: ${schema(val)};`)
  .join(' ')} } }
export interface operations { ${Object.values(spec.paths)
  .flatMap(Object.values)
  .map((op) => `${prop(op.operationId)}: ${operation(op)};`)
  .join(' ')} }
export interface paths { ${Object.entries(spec.paths)
  .map(
    ([path, methods]) =>
      `${prop(path)}: { ${Object.entries(methods)
        .map(([method, op]) => `${method}: operations[${prop(op.operationId)}];`)
        .join(' ')} };`,
  )
  .join(' ')} }
`;
const code = await formatter.format(typeSource, { ...options, filepath: filename });
if (process.argv.includes('--write')) await writeFile(generated, code);
else
  assert.equal(
    await readFile(generated, 'utf8'),
    code,
    'Regenerate the API client using pnpm --filter @prospectflow/api-client generate',
  );
console.log(
  `${actual.length} OpenAPI operations match the route snapshot; generated client is current`,
);
