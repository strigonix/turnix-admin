<script lang="ts">
  import { Badge, Button, Modal } from 'flowbite-svelte';
  import { onMount } from 'svelte';
  import { api, ApiError, madridTime } from './api';
  import type { Role, Token } from './api';

  let { onExpired }: { onExpired: () => void } = $props();
  let tokens = $state<Token[]>([]);
  let loading = $state(true);
  let busy = $state(false);
  let error = $state('');
  let showNew = $state(false);
  let showSecret = $state(false);
  let showRevoke = $state(false);
  let candidate = $state<Token>();
  let label = $state('');
  let role = $state<Role>('user');
  let secret = $state('');
  let copyStatus = $state('');

  $effect(() => {
    if (!showSecret) {
      secret = '';
      copyStatus = '';
    }
  });

  function handle(err: unknown, message: string) {
    if (err instanceof ApiError && err.status === 401) onExpired();
    else error = message;
  }

  async function load() {
    loading = true;
    error = '';
    try {
      tokens = await api<Token[]>('/tokens');
    } catch (err) {
      handle(err, 'No se pudo cargar el listado de tokens.');
    } finally {
      loading = false;
    }
  }

  onMount(() => {
    void load();
  });

  async function issue(event: SubmitEvent) {
    event.preventDefault();
    busy = true;
    error = '';
    try {
      const issued = await api<{ secret: string }>('/tokens', {
        method: 'POST',
        body: JSON.stringify({ label, role }),
      });
      showNew = false;
      secret = issued.secret;
      showSecret = true;
      label = '';
      role = 'user';
      await load();
    } catch (err) {
      handle(err, 'No se pudo emitir el token.');
    } finally {
      busy = false;
    }
  }

  async function revoke() {
    if (!candidate) return;
    busy = true;
    error = '';
    try {
      await api<void>('/tokens/' + candidate.id + '/revoke', {
        method: 'POST',
      });
      showRevoke = false;
      candidate = undefined;
      await load();
    } catch (err) {
      handle(err, 'No se pudo revocar el token.');
    } finally {
      busy = false;
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(secret);
      copyStatus = 'Token copiado.';
    } catch {
      copyStatus = 'Selecciona y copia el token manualmente.';
    }
  }
</script>

<div class="mb-6 flex flex-wrap items-center justify-between gap-3">
  <div>
    <h1 class="text-3xl font-bold tracking-tight">Tokens de API</h1>
    <p class="mt-1 text-sm text-brand-muted">
      Gestiona las claves de acceso al API público de Turnix.
    </p>
  </div>
  <Button
    onclick={() => {
      error = '';
      showNew = true;
    }}
    disabled={busy}>Emitir token</Button
  >
</div>

<div class="panel overflow-hidden">
  {#if error && !showNew && !showRevoke}
    <div class="m-4 flex flex-wrap items-center gap-3">
      <p class="error" role="alert">{error}</p>
      <Button color="alternative" size="sm" onclick={load} disabled={loading}
        >Reintentar</Button
      >
    </div>
  {/if}
  {#if loading}
    <p class="p-6 text-sm text-brand-muted" role="status">Cargando tokens…</p>
  {:else if tokens.length === 0 && !error}
    <p class="p-6 text-sm text-brand-muted">
      Todavía no hay tokens registrados.
    </p>
  {:else if tokens.length > 0}
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <caption class="sr-only">Tokens registrados</caption>
        <thead class="table-heading">
          <tr>
            <th scope="col">Etiqueta</th><th scope="col">Rol</th><th scope="col"
              >Estado</th
            >
            <th scope="col">Creado</th><th scope="col">Última actividad</th><th
              scope="col">Revocado</th
            >
            <th scope="col"><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody class="divide-y divide-brand-line">
          {#each tokens as token (token.id)}
            <tr>
              <th
                scope="row"
                class="min-w-32 break-words font-semibold wrap-anywhere"
                >{token.label}</th
              >
              <td>{token.role === 'owner' ? 'Propietario' : 'Usuario'}</td>
              <td
                ><Badge
                  class={token.revoked_at_utc
                    ? 'revoked-badge'
                    : 'active-badge'}
                  >{token.revoked_at_utc ? 'Revocado' : 'Activo'}</Badge
                ></td
              >
              <td class="whitespace-nowrap"
                >{madridTime(token.created_at_utc)}</td
              >
              <td class="whitespace-nowrap"
                >{madridTime(token.latest_request_utc)}</td
              >
              <td class="whitespace-nowrap"
                >{madridTime(token.revoked_at_utc)}</td
              >
              <td>
                {#if !token.revoked_at_utc}
                  <Button
                    size="xs"
                    color="alternative"
                    aria-label={'Revocar ' + token.label}
                    disabled={busy}
                    onclick={() => {
                      candidate = token;
                      error = '';
                      showRevoke = true;
                    }}>Revocar</Button
                  >
                {/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</div>

<Modal
  title="Emitir token"
  aria-label="Emitir token"
  dismissable={false}
  bind:open={showNew}
  permanent={busy}
>
  <form class="grid gap-4" onsubmit={issue}>
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    <label
      ><span class="label">Etiqueta</span><input
        class="field"
        bind:value={label}
        maxlength="100"
        required
      /></label
    >
    <label>
      <span class="label">Rol</span>
      <select class="field" bind:value={role}>
        <option value="user">Usuario</option><option value="owner"
          >Propietario</option
        >
      </select>
    </label>
    <div class="flex justify-end gap-2">
      <Button
        color="alternative"
        type="button"
        disabled={busy}
        onclick={() => {
          showNew = false;
          error = '';
        }}>Cancelar</Button
      >
      <Button type="submit" disabled={busy || !label.trim()}>Crear token</Button
      >
    </div>
  </form>
</Modal>

<Modal
  title="Token creado"
  aria-label="Token creado"
  dismissable={false}
  bind:open={showSecret}
>
  <p class="mb-3 text-sm text-brand-muted">
    Copia este token ahora. Cuando cierres el diálogo no podrás volver a verlo.
  </p>
  <label>
    <span class="label">Token emitido</span>
    <input
      class="field font-mono"
      value={secret}
      readonly
      autocomplete="off"
      spellcheck={false}
    />
  </label>
  <p class="mt-2 text-sm text-brand-muted" role="status">{copyStatus}</p>
  {#snippet footer()}
    <Button
      color="alternative"
      onclick={() => {
        showSecret = false;
      }}>Cerrar</Button
    >
    <Button onclick={copy}>Copiar token</Button>
  {/snippet}
</Modal>

<Modal
  title="Revocar token"
  aria-label="Revocar token"
  dismissable={false}
  bind:open={showRevoke}
  permanent={busy}
>
  {#if error}<p class="error mb-3" role="alert">{error}</p>{/if}
  <p class="text-sm text-brand-muted">
    El token <strong>{candidate?.label}</strong> dejará de dar acceso al API de Turnix.
    Esta acción es permanente.
  </p>
  {#snippet footer()}
    <Button
      color="alternative"
      disabled={busy}
      onclick={() => {
        showRevoke = false;
        error = '';
      }}>Cancelar</Button
    >
    <Button color="red" disabled={busy} onclick={revoke}
      >Confirmar revocación</Button
    >
  {/snippet}
</Modal>
