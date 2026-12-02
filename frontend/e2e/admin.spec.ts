import { randomUUID } from 'node:crypto';
import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';

async function signIn(page: Page) {
  const username = process.env.TURNIX_ADMIN_E2E_USERNAME;
  const password = process.env.TURNIX_ADMIN_E2E_PASSWORD;
  if (!username || !password)
    throw new Error('Set the disposable E2E administrator credentials.');
  await page.getByLabel('Usuario', { exact: true }).fill(username);
  await page.getByLabel('Contraseña', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Entrar' }).click();
}

test('switches color themes, remembers the choice and follows the system setting', async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto('/#/tokens');
  const themes = page.getByRole('group', { name: 'Tema de color' });
  const system = themes.getByRole('button', { name: 'Sistema' });
  const light = themes.getByRole('button', { name: 'Claro' });
  const dark = themes.getByRole('button', { name: 'Oscuro' });
  const root = page.locator('html');
  const background = () =>
    root.evaluate((element) => getComputedStyle(element).backgroundColor);

  await expect(system).toHaveAttribute('aria-pressed', 'true');
  const lightBackground = await background();
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect.poll(background).not.toBe(lightBackground);
  const darkBackground = await background();

  await light.click();
  await expect(root).toHaveCSS('background-color', lightBackground);
  await page.reload();
  await expect(light).toHaveAttribute('aria-pressed', 'true');
  await expect(root).toHaveCSS('background-color', lightBackground);

  await page.emulateMedia({ colorScheme: 'light' });
  await dark.click();
  await expect(root).toHaveCSS('background-color', darkBackground);
  await page.reload();
  await expect(dark).toHaveAttribute('aria-pressed', 'true');
  await expect(root).toHaveCSS('background-color', darkBackground);

  await system.click();
  await page.reload();
  await expect(system).toHaveAttribute('aria-pressed', 'true');
  await expect(root).toHaveCSS('background-color', lightBackground);
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(root).toHaveCSS('background-color', darkBackground);
});

test('issues a token, reveals the secret once, revokes it and signs out', async ({
  page,
}) => {
  const label = 'playwright-' + randomUUID();
  await page.goto('/#/tokens');
  await expect(
    page.getByRole('heading', { name: 'Iniciar sesión' }),
  ).toBeVisible();
  await signIn(page);
  await page.getByRole('button', { name: 'Emitir token' }).click();
  const create = page.getByRole('dialog', { name: 'Emitir token' });
  await create.getByLabel('Etiqueta').fill(label);
  await create.getByLabel('Rol').selectOption('owner');
  await create.getByRole('button', { name: 'Crear token' }).click();
  const reveal = page.getByRole('dialog', { name: 'Token creado' });
  const token = reveal.getByLabel('Token emitido');
  await expect(token).toHaveValue(/^[A-Za-z0-9_-]{43}$/);
  const secret = await token.inputValue();
  await reveal.getByRole('button', { name: 'Cerrar', exact: true }).click();
  await expect(reveal).toHaveCount(0);
  const row = page.getByRole('row').filter({ hasText: label });
  await expect(row).toContainText('Propietario');
  await expect(row).toContainText('Activo');
  await page.reload();
  await expect(row).toBeVisible();
  await expect(page.locator('main')).not.toContainText(secret);
  await expect(page.getByLabel('Token emitido')).toHaveCount(0);
  await row.getByRole('button', { name: 'Revocar ' + label }).click();
  const revoke = page.getByRole('dialog', { name: 'Revocar token' });
  await revoke.getByRole('button', { name: 'Confirmar revocación' }).click();
  await expect(row).toContainText('Revocado');
  await expect(row.getByRole('button')).toHaveCount(0);
  await page.getByRole('button', { name: 'Cerrar sesión' }).click();
  await expect(
    page.getByRole('heading', { name: 'Iniciar sesión' }),
  ).toBeVisible();
});

test('combines BOE filters, changes page size, jumps to a page and opens details', async ({
  page,
}) => {
  await page.goto('/#/tokens');
  await signIn(page);
  await page.getByRole('link', { name: 'Fallos del BOE' }).click();
  await expect(page).toHaveURL(/#\/failures$/);
  await expect(page.getByText('1–25 de 54 · Página 1 de 3')).toBeVisible();
  await page.getByLabel('Fallo desde').fill('2026-11-28T13:00');
  await page.getByLabel('Fallo hasta').fill('2026-11-28T13:00');
  await page
    .getByLabel('Día de publicación', { exact: true })
    .fill('2026-11-27');
  await page
    .getByRole('combobox', { name: 'Fase', exact: true })
    .selectOption('document');
  await page.getByLabel('Identificador BOE').fill('boe-a-2026-10001');
  await page.getByLabel('Texto del motivo').fill('100%');
  await page
    .getByRole('combobox', { name: 'Orden' })
    .selectOption('publication_day:asc');
  await page
    .getByRole('combobox', { name: 'Filas por página' })
    .selectOption('50');
  await page.getByRole('button', { name: 'Aplicar filtros' }).click();
  await expect(page.getByText('1–50 de 52 · Página 1 de 2')).toBeVisible();
  await expect(page.getByRole('row').nth(1)).toContainText('Document 1 failed');
  await page.getByLabel('Número de página').fill('2');
  await page.getByRole('button', { name: 'Ir', exact: true }).click();
  await expect(page.getByText('51–52 de 52 · Página 2 de 2')).toBeVisible();
  await expect(
    page.getByRole('combobox', { name: 'Fase', exact: true }),
  ).toHaveValue('document');
  await page
    .getByRole('button', { name: /Ver detalle del fallo/ })
    .first()
    .click();
  const detail = page.getByRole('dialog', { name: 'Detalle del fallo' });
  await expect(detail).toContainText('Document 51 failed 100% validation.');
  await expect(detail).toContainText('13:00:00');
  await detail.getByRole('button', { name: 'Cerrar', exact: true }).click();
  await page.getByRole('button', { name: 'Limpiar filtros' }).click();
  await expect(page.getByText('1–25 de 54 · Página 1 de 3')).toBeVisible();
});

test('resolves a failure and finds its note in the resolved filter', async ({
  page,
}) => {
  await page.goto('/#/failures');
  await signIn(page);
  await expect(page.getByLabel('Estado del fallo')).toHaveValue('pending');
  await page.getByLabel('Texto del motivo').fill('Unrelated document failure');
  await page.getByRole('button', { name: 'Aplicar filtros' }).click();
  const failure = page
    .getByRole('row')
    .filter({ hasText: 'Unrelated document failure' });
  await failure.getByRole('button', { name: /Ver detalle del fallo/ }).click();
  const detail = page.getByRole('dialog', { name: 'Detalle del fallo' });
  await detail
    .getByLabel('Nota de resolución (opcional)')
    .fill('Reprocesado y verificado.');
  await detail.getByRole('button', { name: 'Marcar como resuelto' }).click();
  await expect(page.getByText('Fallo marcado como resuelto.')).toBeVisible();
  await expect(
    page.getByRole('row').filter({ hasText: 'Unrelated document failure' }),
  ).toHaveCount(0);
  await page.getByLabel('Estado del fallo').selectOption('resolved');
  await page.getByRole('button', { name: 'Aplicar filtros' }).click();
  await failure.getByRole('button', { name: /Ver detalle del fallo/ }).click();
  await expect(detail.getByText('Reprocesado y verificado.')).toBeVisible();
  await expect(detail.getByText(/Resuelto el/)).toBeVisible();
  await expect(
    detail.getByRole('button', { name: 'Marcar como resuelto' }),
  ).toHaveCount(0);
});
