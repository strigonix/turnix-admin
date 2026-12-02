<script lang="ts">
  import { Button } from 'flowbite-svelte';
  import { onMount } from 'svelte';
  import wordmark from './brand/turnix-logo-sticker.svg';
  import emblem from './brand/strigonix-icon.svg';
  import { api, ApiError } from './api';
  import Failures from './Failures.svelte';
  import Tokens from './Tokens.svelte';
  import { loadTheme, saveTheme, type Theme } from './theme';

  const themes = [
    { value: 'system', label: 'Sistema' },
    { value: 'light', label: 'Claro' },
    { value: 'dark', label: 'Oscuro' },
  ] satisfies { value: Theme; label: string }[];

  let theme = $state(loadTheme());

  let username = $state('');
  let inputUser = $state('');
  let password = $state('');
  let checking = $state(true);
  let busy = $state(false);
  let error = $state('');
  let section = $state<'tokens' | 'failures'>('tokens');

  function syncRoute() {
    section = window.location.hash === '#/failures' ? 'failures' : 'tokens';
  }

  function sessionExpired() {
    username = '';
    error = 'La sesión ha caducado. Vuelve a iniciar sesión.';
  }

  async function restoreSession() {
    checking = true;
    error = '';
    try {
      username = (await api<{ username: string }>('/session')).username;
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 401)) {
        error =
          'No se pudo comprobar la sesión. Comprueba que Turnix Admin está en marcha.';
      }
    } finally {
      checking = false;
    }
  }

  onMount(() => {
    syncRoute();
    void restoreSession();
  });

  async function signIn(event: SubmitEvent) {
    event.preventDefault();
    busy = true;
    error = '';
    try {
      username = (
        await api<{ username: string }>('/session', {
          method: 'POST',
          body: JSON.stringify({ username: inputUser, password }),
        })
      ).username;
    } catch (err) {
      error =
        err instanceof ApiError && err.status === 401
          ? 'Usuario o contraseña incorrectos.'
          : 'No se pudo iniciar sesión.';
    } finally {
      password = '';
      busy = false;
    }
  }

  async function signOut() {
    busy = true;
    error = '';
    try {
      await api<void>('/session', { method: 'DELETE' });
      username = '';
      inputUser = '';
    } catch {
      error = 'No se pudo cerrar la sesión. Inténtalo de nuevo.';
    } finally {
      busy = false;
    }
  }
</script>

{#snippet themeSwitch()}
  <div class="theme-switch" role="group" aria-label="Tema de color">
    {#each themes as option (option.value)}
      <button
        type="button"
        aria-pressed={theme === option.value}
        onclick={() => {
          theme = option.value;
          saveTheme(theme);
        }}>{option.label}</button
      >
    {/each}
  </div>
{/snippet}

{#snippet brand()}
  <img src={emblem} width="36" height="36" alt="" />
  <img src={wordmark} width="112" height="39" alt="TURnix" />
  <span class="text-sm font-semibold text-brand-accent">Admin</span>
{/snippet}

<svelte:window onhashchange={syncRoute} />

<!-- svelte-ignore a11y_no_noninteractive_tabindex (The scroll region needs keyboard focus.) -->
<div
  class="page-scroll"
  role="region"
  aria-label="Contenido de la página"
  tabindex="0"
>
  {#if checking}
    <p class="p-8 text-sm text-brand-muted" role="status">
      Comprobando sesión…
    </p>
  {:else if !username}
    <main class="grid flex-1 place-items-center p-4">
      <section class="panel w-full max-w-md p-7 sm:p-9">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-2">{@render brand()}</div>
          {@render themeSwitch()}
        </div>
        <h1 class="mt-3 text-3xl font-bold tracking-tight">Iniciar sesión</h1>
        <form class="mt-6 grid gap-4" onsubmit={signIn}>
          {#if error}<p class="error" role="alert">{error}</p>{/if}
          <label>
            <span class="label">Usuario</span>
            <input
              class="field"
              autocomplete="username"
              bind:value={inputUser}
              maxlength="256"
              required
            />
          </label>
          <label>
            <span class="label">Contraseña</span>
            <input
              class="field"
              type="password"
              autocomplete="current-password"
              bind:value={password}
              maxlength="1024"
              required
            />
          </label>
          <Button type="submit" class="mt-1 w-full" disabled={busy}
            >Entrar</Button
          >
        </form>
      </section>
    </main>
  {:else}
    <header class="border-b border-brand-line bg-brand-shell">
      <div
        class="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-8"
      >
        <a href="#/tokens" class="flex items-center gap-2">{@render brand()}</a>
        <div class="flex flex-wrap items-center gap-3">
          {@render themeSwitch()}
          <span class="text-sm text-brand-muted">{username}</span>
          <Button
            size="sm"
            color="alternative"
            onclick={signOut}
            disabled={busy}>Cerrar sesión</Button
          >
        </div>
      </div>
    </header>
    <div
      class="mx-auto w-full max-w-screen-2xl flex-1 lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]"
    >
      <nav
        aria-label="Administración"
        class="flex gap-2 border-b border-brand-line bg-brand-shell p-4 lg:flex-col lg:border-r lg:border-b-0 lg:pt-8"
      >
        <a
          href="#/tokens"
          aria-current={section === 'tokens' ? 'page' : undefined}
          class="rounded-lg px-3 py-2 text-sm font-medium hover:bg-brand-inset aria-[current=page]:bg-brand-selected aria-[current=page]:text-brand-selected-text"
          >Tokens de API</a
        >
        <a
          href="#/failures"
          aria-current={section === 'failures' ? 'page' : undefined}
          class="rounded-lg px-3 py-2 text-sm font-medium hover:bg-brand-inset aria-[current=page]:bg-brand-selected aria-[current=page]:text-brand-selected-text"
          >Fallos del BOE</a
        >
      </nav>
      <main class="min-w-0 p-4 sm:p-8">
        {#if error}<p class="error mb-5" role="alert">{error}</p>{/if}
        {#if section === 'tokens'}
          <Tokens onExpired={sessionExpired} />
        {:else}
          <Failures onExpired={sessionExpired} />
        {/if}
      </main>
    </div>
  {/if}
</div>

<footer class="site-footer">
  <div
    class="mx-auto max-w-screen-2xl px-4 py-2.5 text-sm text-brand-muted sm:px-8"
  >
    TURnix Admin
  </div>
</footer>
