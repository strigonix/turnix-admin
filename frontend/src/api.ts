/** Turnix API access levels. */
export type Role = 'user' | 'owner';

/** Token metadata available after issuance. */
export interface Token {
  id: number;
  label: string;
  role: Role;
  created_at_utc: string;
  revoked_at_utc: string | null;
  latest_request_utc: string | null;
}

/** An error recorded during BOE ingestion. */
export interface Failure {
  id: number;
  occurred_at_utc: string;
  publication_day: string;
  phase: string;
  boe_id: string | null;
  reason: string;
  resolved_at_utc: string | null;
  resolution_note: string | null;
}

/** The requested slice of matching ingestion failures. */
export interface FailurePage {
  items: Failure[];
  total: number;
  page: number;
  page_size: number;
}

/** A request error with an HTTP status for session handling. */
export class ApiError extends Error {
  constructor(public readonly status: number) {
    super(
      status === 401
        ? 'La sesión no está disponible.'
        : 'No se pudo completar la solicitud.',
    );
  }
}

/** Call the administration API using the browser's session cookie. */
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set('X-Turnix-Admin', '1');
  if (options.body) headers.set('Content-Type', 'application/json');
  const response = await fetch('/api' + path, {
    ...options,
    headers,
    cache: 'no-store',
  });
  if (!response.ok) throw new ApiError(response.status);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** Format a timestamp from the API in the Europe/Madrid time zone. */
export function madridTime(value: string | null): string {
  return value
    ? new Intl.DateTimeFormat('es-ES', {
        dateStyle: 'short',
        timeStyle: 'medium',
        timeZone: 'Europe/Madrid',
      }).format(new Date(value))
    : '—';
}
