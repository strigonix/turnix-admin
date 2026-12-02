/** Filter form values before they are converted to API query parameters. */
export interface FailureFilters {
  from: string;
  to: string;
  publicationDay: string;
  phase: string;
  boeId: string;
  reason: string;
  status: 'pending' | 'resolved' | 'all';
  order: string;
  pageSize: string;
}

/** Default filters for the first visit and for clearing the form. */
export function initialFilters(): FailureFilters {
  return {
    from: '',
    to: '',
    publicationDay: '',
    phase: '',
    boeId: '',
    reason: '',
    status: 'pending',
    order: 'occurred_at:desc',
    pageSize: '25',
  };
}

/** Convert browser-local date inputs to UTC bounds and serialize the applied filters. */
export function failureQuery(
  filters: FailureFilters,
  page: number,
): URLSearchParams {
  const from = filters.from ? new Date(filters.from) : undefined;
  const to = filters.to ? new Date(filters.to) : undefined;
  if (to) to.setSeconds(59, 999);
  if (from && to && from > to) {
    throw new RangeError(
      'La fecha final debe ser posterior o igual a la inicial.',
    );
  }
  const [sort, direction] = filters.order.split(':');
  const params = new URLSearchParams({
    status: filters.status,
    sort,
    direction,
    page: String(page),
    page_size: filters.pageSize,
  });
  if (from) params.set('occurred_from', from.toISOString());
  if (to) params.set('occurred_to', to.toISOString());
  if (filters.publicationDay)
    params.set('publication_day', filters.publicationDay);
  if (filters.phase) params.set('phase', filters.phase);
  if (filters.boeId.trim())
    params.set('boe_id', filters.boeId.trim().toUpperCase());
  if (filters.reason.trim()) params.set('reason', filters.reason.trim());
  return params;
}
