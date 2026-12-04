import type { DbPool } from '../src/db.js';
import { createPool } from '../src/db.js';
import { migrate } from '../src/migrator.js';

export const databaseUrl = process.env.CHAT_TEST_DATABASE_URL;
export function assertLocalTestDatabaseUrl(databaseUrl: string, databaseName: string) {
  let url: URL;
  try {
    url = new URL(databaseUrl);
  } catch {
    throw new Error(`Test database URL must point to the isolated ${databaseName} database on a local PostgreSQL server`);
  }
  const host = url.hostname.toLowerCase();
  const isLoopbackHost = host === 'localhost' || host === '127.0.0.1' || host === '[::1]';
  const hasHostOverride = ['host', 'hostaddr', 'service'].some((key) => url.searchParams.has(key));
  if (
    !['postgresql:', 'postgresql+psycopg:'].includes(url.protocol) ||
    url.pathname !== `/${databaseName}` ||
    !isLoopbackHost ||
    hasHostOverride
  ) {
    throw new Error(`Test database URL must point to the isolated ${databaseName} database on a local PostgreSQL server`);
  }
}

export const connectTestPool = async (): Promise<DbPool> => {
  if (!databaseUrl) throw new Error('CHAT_TEST_DATABASE_URL is required');
  assertLocalTestDatabaseUrl(databaseUrl, 'matchmaker_chat_test');
  const pool = createPool(databaseUrl);
  await migrate(pool);
  return pool;
};

export async function clearTestData(pool: DbPool) {
  await pool.query('TRUNCATE conversation CASCADE');
}
