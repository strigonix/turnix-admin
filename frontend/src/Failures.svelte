<script lang="ts">
  import CardWidget from 'flowbite-svelte-admin-dashboard/CardWidget.svelte';
  import { Badge, Button, Modal } from 'flowbite-svelte';
  import { onMount } from 'svelte';
  import { api, ApiError, madridTime } from './api';
  import type { Failure, FailurePage } from './api';
  import { failureQuery, initialFilters } from './failure-filters';

  let { onExpired }: { onExpired: () => void } = $props();
  let draft = $state(initialFilters());
  let applied = initialFilters();
  let result = $state<FailurePage>({
    items: [],
    total: 0,
    page: 1,
    page_size: 25,
  });
  let phases = $state<string[]>([]);
  let loading = $state(true);
  let error = $state('');
  let phaseError = $state(false);
  let pageInput = $state<number | undefined>(1);
  let detail = $state<Failure>();
  let showDetail = $state(false);
  let resolutionNote = $state('');
  let resolutionError = $state('');
  let resolutionSaved = $state(false);
  let resolving = $state(false);
  const localZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  let pages = $derived(Math.max(1, Math.ceil(result.total / result.page_size)));
  let offset = $derived((result.page - 1) * result.page_size);
  let activeFilterCount = $state(0);

  async function load(page: number, filters = applied) {
    loading = true;
    error = '';
    try {
      const query = failureQuery(filters, page);
      result = await api<FailurePage>('/failures?' + query.toString());
      applied = { ...filters };
      activeFilterCount = [
        filters.status !== 'pending',
        filters.from,
        filters.to,
        filters.publicationDay,
        filters.phase,
        filters.boeId.trim(),
        filters.reason.trim(),
      ].filter(Boolean).length;
      pageInput = result.page;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else
        error =
          err instanceof RangeError
            ? err.message
            : 'No se pudieron consultar los fallos.';
    } finally {
      loading = false;
    }
  }

  async function loadPhases() {
    phaseError = false;
    try {
      phases = await api<string[]>('/failure-phases');
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else phaseError = true;
    }
  }

  onMount(() => {
    void load(1);
    void loadPhases();
  });

  function apply(event: SubmitEvent) {
    event.preventDefault();
    void load(1, { ...draft });
  }

  function openDetail(failure: Failure) {
    detail = failure;
    resolutionNote = '';
    resolutionError = '';
    resolutionSaved = false;
    showDetail = true;
  }

  async function resolveFailure() {
    if (!detail || detail.resolved_at_utc || resolving) return;
    resolving = true;
    resolutionError = '';
    try {
      await api<void>('/failures/' + detail.id + '/resolve', {
        method: 'POST',
        body: JSON.stringify({ note: resolutionNote.trim() || null }),
      });
      showDetail = false;
      resolutionSaved = true;
      await load(result.page);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onExpired();
      else resolutionError = 'No se pudo marcar el fallo como resuelto.';
    } finally {
      resolving = false;
    }
  }

  function clear() {
    draft = initialFilters();
    void load(1, { ...draft });
  }
</script>

<div class="mb-6">
  <h1 class="text-3xl font-bold tracking-tight">Fallos del BOE</h1>
  <p class="mt-1 text-sm text-brand-muted">
    Consulta los errores registrados durante la ingesta de publicaciones.
  </p>
</div>

{#if resolutionSaved}
  <p class="mb-4 active-badge rounded-lg p-3 text-sm" role="status">
    Fallo marcado como resuelto.
  </p>
{/if}

<section class="panel mb-5 p-4 sm:p-5" aria-labelledby="filters-heading">
  <div class="mb-4 flex items-center gap-2">
    <h2 id="filters-heading" class="text-base font-semibold">Filtrar fallos</h2>
    {#if activeFilterCount}<Badge class="info-badge"
        >{activeFilterCount} activos</Badge
      >{/if}
  </div>
  <form onsubmit={apply} class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <label>
      <span class="label">Estado del fallo</span>
      <select class="field" bind:value={draft.status}>
        <option value="pending">Pendientes</option>
        <option value="resolved">Resueltos</option>
        <option value="all">Todos</option>
      </select>
    </label>
    <label>
      <span class="label">Fallo desde</span>
      <input
        class="field"
        type="datetime-local"
        bind:value={draft.from}
        aria-describedby="filter-zone"
      />
    </label>
    <label>
      <span class="label">Fallo hasta</span>
      <input
        class="field"
        type="datetime-local"
        bind:value={draft.to}
        aria-describedby="filter-zone"
      />
    </label>
    <label
      ><span class="label">Día de publicación</span><input
        class="field"
        type="date"
        bind:value={draft.publicationDay}
      /></label
    >
    <label>
      <span class="label">Fase</span>
      {#if phaseError}
        <input class="field" bind:value={draft.phase} maxlength="32" />
      {:else}
        <select class="field" bind:value={draft.phase}>
          <option value="">Todas</option>
          {#each phases as phase (phase)}<option value={phase}>{phase}</option
            >{/each}
        </select>
      {/if}
    </label>
    <label
      ><span class="label">Identificador BOE</span><input
        class="field"
        placeholder="BOE-A-2024-6302"
        bind:value={draft.boeId}
        maxlength="30"
      /></label
    >
    <label
      ><span class="label">Texto del motivo</span><input
        class="field"
        bind:value={draft.reason}
        maxlength="200"
      /></label
    >
    <label>
      <span class="label">Orden</span>
      <select class="field" bind:value={draft.order}>
        <option value="occurred_at:desc">Fallo más reciente</option>
        <option value="occurred_at:asc">Fallo más antiguo</option>
        <option value="publication_day:desc">Publicación más reciente</option>
        <option value="publication_day:asc">Publicación más antigua</option>
      </select>
    </label>
    <label>
      <span class="label">Filas por página</span>
      <select class="field" bind:value={draft.pageSize}
        ><option>25</option><option>50</option><option>100</option></select
      >
    </label>
    <div
      class="flex flex-wrap items-center justify-between gap-3 sm:col-span-2 xl:col-span-4"
    >
      <p id="filter-zone" class="text-xs text-brand-muted">
        Intervalo en la zona de tu navegador ({localZone}). Los resultados se
        muestran en Europe/Madrid.
      </p>
      <div class="flex flex-wrap gap-2">
        <Button
          type="button"
          color="alternative"
          disabled={loading}
          onclick={clear}>Limpiar filtros</Button
        >
        <Button type="submit" disabled={loading}>Aplicar filtros</Button>
      </div>
    </div>
  </form>
</section>

<section aria-label="Resultados" aria-busy={loading}>
  <CardWidget title="Resultados" class="w-full overflow-hidden p-4 sm:p-5">
    <div role="status" aria-live="polite">
      {#if loading}
        <span class="text-sm text-brand-muted">Consultando fallos…</span>
      {:else}
        <p class="my-3 text-sm text-brand-muted">
          Coincidencias: <strong>{result.total}</strong>
        </p>
      {/if}
    </div>
    {#if error}<p class="error mx-4 mb-4" role="alert">{error}</p>{/if}
    {#if result.items.length > 0}
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <caption class="sr-only">Fallos registrados</caption>
          <thead class="table-heading">
            <tr>
              <th scope="col">Fecha y hora (Madrid)</th><th scope="col"
                >Publicación</th
              >
              <th scope="col">Fase</th><th scope="col">Identificador BOE</th>
              <th scope="col">Motivo</th><th scope="col">Estado</th><th
                scope="col"><span class="sr-only">Acciones</span></th
              >
            </tr>
          </thead>
          <tbody class="divide-y divide-brand-line">
            {#each result.items as failure (failure.id)}
              <tr>
                <td class="whitespace-nowrap"
                  >{madridTime(failure.occurred_at_utc)}</td
                >
                <td class="whitespace-nowrap">{failure.publication_day}</td>
                <td><Badge color="gray">{failure.phase}</Badge></td>
                <td class="whitespace-nowrap">{failure.boe_id ?? '—'}</td>
                <td class="min-w-48 break-words wrap-anywhere"
                  ><span class="line-clamp-2">{failure.reason}</span></td
                >
                <td>
                  <Badge
                    class={failure.resolved_at_utc
                      ? 'active-badge'
                      : 'info-badge'}
                  >
                    {failure.resolved_at_utc ? 'Resuelto' : 'Pendiente'}
                  </Badge>
                </td>
                <td
                  ><Button
                    color="alternative"
                    size="xs"
                    aria-label={'Ver detalle del fallo ' + failure.id}
                    onclick={() => openDetail(failure)}>Ver detalle</Button
                  ></td
                >
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
      <nav
        aria-label="Paginación de fallos"
        class="flex flex-wrap items-center justify-between gap-3 border-t border-brand-line p-4"
      >
        <p class="text-sm text-brand-muted">
          {offset + 1}–{offset + result.items.length} de {result.total} · Página {result.page}
          de {pages}
        </p>
        <div class="flex flex-wrap items-center gap-2">
          <Button
            color="alternative"
            size="xs"
            disabled={loading || result.page === 1}
            onclick={() => load(1)}>Primera</Button
          >
          <Button
            color="alternative"
            size="xs"
            disabled={loading || result.page === 1}
            onclick={() => load(result.page - 1)}>Anterior</Button
          >
          <form
            class="flex items-center gap-1"
            onsubmit={(event) => {
              event.preventDefault();
              if (pageInput !== undefined) void load(pageInput);
            }}
          >
            <input
              class="field w-20"
              type="number"
              min="1"
              max={pages}
              step="1"
              required
              bind:value={pageInput}
              aria-label="Número de página"
              disabled={loading || pages === 1}
            />
            <Button
              color="alternative"
              size="xs"
              type="submit"
              disabled={loading || pages === 1}>Ir</Button
            >
          </form>
          <Button
            color="alternative"
            size="xs"
            disabled={loading || result.page === pages}
            onclick={() => load(result.page + 1)}>Siguiente</Button
          >
          <Button
            color="alternative"
            size="xs"
            disabled={loading || result.page === pages}
            onclick={() => load(pages)}>Última</Button
          >
        </div>
      </nav>
    {:else if !loading && !error}
      <p class="border-t border-brand-line p-5 text-sm text-brand-muted">
        No hay fallos que coincidan con los filtros.
      </p>
    {/if}
  </CardWidget>
</section>

<Modal
  title="Detalle del fallo"
  aria-label="Detalle del fallo"
  bind:open={showDetail}
  dismissable={false}
>
  {#if detail}
    <dl class="grid grid-cols-2 gap-3 text-sm">
      <dt>Fecha y hora (Madrid)</dt>
      <dd>{madridTime(detail.occurred_at_utc)}</dd>
      <dt>Día de publicación</dt>
      <dd>{detail.publication_day}</dd>
      <dt>Fase</dt>
      <dd>{detail.phase}</dd>
      <dt>Identificador BOE</dt>
      <dd>{detail.boe_id ?? '—'}</dd>
    </dl>
    <h3 class="mt-4 text-sm font-semibold">Motivo</h3>
    <p
      class="mt-2 rounded-lg bg-brand-inset p-3 text-sm wrap-anywhere whitespace-pre-wrap"
    >
      {detail.reason}
    </p>
    {#if detail.resolved_at_utc}
      <h3 class="mt-4 text-sm font-semibold">Resolución</h3>
      <p class="mt-2 text-sm">
        Resuelto el {madridTime(detail.resolved_at_utc)} (Madrid)
      </p>
      {#if detail.resolution_note}
        <p class="mt-2 text-sm wrap-anywhere whitespace-pre-wrap">
          {detail.resolution_note}
        </p>
      {/if}
    {:else}
      <label class="mt-4 block">
        <span class="label">Nota de resolución (opcional)</span>
        <textarea
          class="field"
          rows="3"
          maxlength="1000"
          bind:value={resolutionNote}
          disabled={resolving}
        ></textarea>
      </label>
      {#if resolutionError}<p class="error mt-3" role="alert">
          {resolutionError}
        </p>{/if}
    {/if}
  {/if}
  {#snippet footer()}
    <Button
      color="alternative"
      disabled={resolving}
      onclick={() => {
        showDetail = false;
      }}>Cerrar</Button
    >
    {#if detail && !detail.resolved_at_utc}
      <Button onclick={resolveFailure} disabled={resolving}
        >Marcar como resuelto</Button
      >
    {/if}
  {/snippet}
</Modal>
