import { mount, unmount } from 'svelte';
import { page } from 'vitest/browser';
import { afterEach, expect, test, vi } from 'vitest';
import App from './App.svelte';
import type { Failure, Token } from './api';

const timestamp = '2026-11-28T12:00:00Z';
const token: Token = {
  id: 1,
  label: 'Test client',
  role: 'owner',
  created_at_utc: timestamp,
  revoked_at_utc: null,
  latest_request_utc: null,
};
const failure: Failure = {
  id: 1,
  occurred_at_utc: timestamp,
  publication_day: '2026-11-28',
  phase: 'document',
  boe_id: 'BOE-A-2026-10001',
  reason: 'Incomplete document',
  resolved_at_utc: null,
  resolution_note: null,
};
const button = (name: string) =>
  page.getByRole('button', { name, exact: true });
const json = (body: unknown, status = 200) => Response.json(body, { status });
const empty = () => new Response(null, { status: 204 });
let app: ReturnType<typeof mount> | undefined;
let target: HTMLElement | undefined;

function start(
  route: string,
  handler: (url: URL, init: RequestInit) => Response,
) {
  history.replaceState(null, '', '#' + route);
  vi.stubGlobal(
    'fetch',
    vi.fn((path: string, init: RequestInit) =>
      Promise.resolve(handler(new URL(path, location.origin), init)),
    ),
  );
  target = document.createElement('div');
  document.body.append(target);
  app = mount(App, { target });
}

afterEach(async () => {
  if (app) await unmount(app);
  target?.remove();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  localStorage.clear();
});

test('rejects invalid credentials, then issues and revokes a token in the recovered session', async () => {
  let loginAttempts = 0;
  let currentToken: Token | undefined;
  const writeText = vi
    .spyOn(navigator.clipboard, 'writeText')
    .mockResolvedValue();
  start('/tokens', (url, init) => {
    switch (url.pathname) {
      case '/api/session':
        if (init.method === 'POST') {
          return ++loginAttempts === 1
            ? json({}, 401)
            : json({ username: 'admin' });
        }
        return init.method === 'DELETE' ? empty() : json({}, 401);
      case '/api/tokens':
        if (init.method === 'POST') {
          expect(JSON.parse(String(init.body))).toEqual({
            label: token.label,
            role: 'owner',
          });
          currentToken = token;
          return json({ secret: 'issued-once' });
        }
        return json(currentToken ? [currentToken] : []);
      case '/api/tokens/1/revoke':
        currentToken = { ...token, revoked_at_utc: timestamp };
        return empty();
      default:
        throw new Error(url.pathname);
    }
  });

  await page.getByLabelText('Usuario', { exact: true }).fill('admin');
  await page.getByLabelText('Contraseña', { exact: true }).fill('wrong');
  await button('Entrar').click();
  await expect.element(page.getByRole('alert')).toBeVisible();
  await page.getByLabelText('Contraseña', { exact: true }).fill('correct');
  await button('Entrar').click();
  await button('Emitir token').click();
  await page.getByLabelText('Etiqueta').fill(token.label);
  await page.getByLabelText('Rol').selectOptions('owner');
  await button('Crear token').click();
  await expect
    .element(page.getByLabelText('Token emitido'))
    .toHaveValue('issued-once');
  await button('Copiar token').click();
  expect(writeText).toHaveBeenCalledWith('issued-once');
  await page
    .getByRole('dialog', { name: 'Token creado' })
    .getByRole('button', { name: 'Cerrar', exact: true })
    .click();
  await button('Revocar Test client').click();
  await button('Confirmar revocación').click();
  await expect
    .element(page.getByRole('row').filter({ hasText: token.label }))
    .toHaveTextContent('Revocado');
  await button('Cerrar sesión').click();
  await expect
    .element(page.getByRole('heading', { name: 'Iniciar sesión' }))
    .toBeVisible();
});

test('uses the active BOE filters across pages and can resolve a failure with a note', async () => {
  let resolved = false;
  const queries: URLSearchParams[] = [];
  start('/failures', (url, init) => {
    switch (url.pathname) {
      case '/api/session':
        return json({ username: 'admin' });
      case '/api/failure-phases':
        return json(['document']);
      case '/api/failures': {
        const query = url.searchParams;
        queries.push(query);
        const currentPage = Number(query.get('page'));
        const matching = (query.get('status') === 'resolved') === resolved;
        return json({
          items: matching
            ? [{ ...failure, resolved_at_utc: resolved ? timestamp : null }]
            : [],
          total: matching ? 31 : 0,
          page: currentPage,
          page_size: Number(query.get('page_size')) || 25,
        });
      }
      case '/api/failures/1/resolve':
        expect(JSON.parse(String(init.body))).toEqual({
          note: 'Verified again',
        });
        resolved = true;
        return empty();
      default:
        throw new Error(url.pathname);
    }
  });

  await page.getByLabelText('Texto del motivo').fill('Incomplete');
  await button('Aplicar filtros').click();
  await button('Siguiente').click();
  await expect.poll(() => queries.at(-1)?.get('page')).toBe('2');
  expect([...queries.at(-1)!.values()]).toContain('Incomplete');
  await button('Anterior').click();
  await expect.poll(() => queries.at(-1)?.get('page')).toBe('1');
  await page.getByRole('button', { name: /Ver detalle del fallo/ }).click();
  await page
    .getByLabelText('Nota de resolución (opcional)')
    .fill('Verified again');
  await button('Marcar como resuelto').click();
  await expect
    .element(page.getByText('Fallo marcado como resuelto.'))
    .toBeVisible();
  await expect
    .element(page.getByRole('row').filter({ hasText: failure.reason }))
    .not.toBeInTheDocument();
  await button('Limpiar filtros').click();
});
