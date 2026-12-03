import { describe, expect, it } from 'vitest';
import { assertLocalTestDatabaseUrl } from './db-test-helpers.js';

describe('isolated PostgreSQL test URL guard', () => {
  it.each([
    'postgresql://test:test@db.example.com:5432/matchmaker_chat_test',
    'postgresql://test:test@127.0.0.1:5432/matchmaker_chat_test?host=production-db',
    'postgresql://test:test@127.0.0.1:5432/matchmaker_chat_test?hostaddr=203.0.113.1',
    'postgresql://test:test@127.0.0.1:5432/matchmaker_chat_test?service=production',
    'postgresql://test:test@127.0.0.1:5432/matchmaker_test_api',
  ])('rejects unsafe URL %s', (databaseUrl) => {
    expect(() => assertLocalTestDatabaseUrl(databaseUrl, 'matchmaker_chat_test')).toThrow(
      'local PostgreSQL server',
    );
  });

  it('accepts only the expected test database on loopback', () => {
    expect(() => assertLocalTestDatabaseUrl(
      'postgresql://test:test@127.0.0.1:55433/matchmaker_chat_test',
      'matchmaker_chat_test',
    )).not.toThrow();
    expect(() => assertLocalTestDatabaseUrl(
      'postgresql+psycopg://test:test@127.0.0.1:55432/matchmaker_test_api',
      'matchmaker_test_api',
    )).not.toThrow();
  });
});
