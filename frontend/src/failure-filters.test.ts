import { describe, expect, it } from 'vitest';
import { failureQuery, initialFilters } from './failure-filters';

describe('failureQuery', () => {
  it('omits empty filters and defaults to newest first', () => {
    expect(Object.fromEntries(failureQuery(initialFilters(), 1))).toEqual({
      status: 'pending',
      sort: 'occurred_at',
      direction: 'desc',
      page: '1',
      page_size: '25',
    });
  });

  it('combines all supported fields and preserves them across pages', () => {
    const filters = {
      ...initialFilters(),
      status: 'resolved' as const,
      from: '2026-11-28T13:00',
      to: '2026-11-28T13:00',
      publicationDay: '2026-11-27',
      phase: 'document',
      boeId: ' boe-a-2026-10001 ',
      reason: ' 100% ',
      order: 'publication_day:asc',
      pageSize: '50',
    };
    const second = Object.fromEntries(failureQuery(filters, 2));
    expect(second).toEqual({
      status: 'resolved',
      sort: 'publication_day',
      direction: 'asc',
      page: '2',
      page_size: '50',
      occurred_from: new Date(filters.from).toISOString(),
      occurred_to: new Date(
        new Date(filters.to).getTime() + 59_999,
      ).toISOString(),
      publication_day: '2026-11-27',
      phase: 'document',
      boe_id: 'BOE-A-2026-10001',
      reason: '100%',
    });
    expect(Object.fromEntries(failureQuery(filters, 3))).toEqual({
      ...second,
      page: '3',
    });
  });

  it('rejects an inverted interval', () => {
    expect(() =>
      failureQuery(
        {
          ...initialFilters(),
          from: '2026-11-28T14:00',
          to: '2026-11-28T13:00',
        },
        1,
      ),
    ).toThrow(RangeError);
  });
});
