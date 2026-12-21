import type { Pool } from 'pg';
import WebSocket from 'ws';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { BackendError } from '../src/backend-client.js';
import { loadConfig } from '../src/config.js';
import { createServer } from '../src/server.js';

const config = loadConfig({ CHAT_DATABASE_URL: 'postgresql://test:test@localhost/test', MATCHMAKER_API_URL: 'http://localhost:8000' });
type Event = { type: string; online_count?: number; message?: { id: string; body: string; recipient_count: number } };

function inbox(socket: WebSocket) {
  const buffered: Event[] = [];
  const waiting: Array<{ type: string; resolve: (event: Event) => void }> = [];
  socket.on('message', (raw) => {
    const event = JSON.parse(raw.toString()) as Event;
    const index = waiting.findIndex((entry) => entry.type === event.type);
    if (index < 0) buffered.push(event);
    else waiting.splice(index, 1)[0]!.resolve(event);
  });
  return (type: string): Promise<Event> => {
    const index = buffered.findIndex((event) => event.type === type);
    if (index >= 0) return Promise.resolve(buffered.splice(index, 1)[0]!);
    return new Promise((resolve, reject) => {
      const entry = { type, resolve: (event: Event) => { clearTimeout(timeout); resolve(event); } };
      const timeout = setTimeout(() => {
        const index = waiting.indexOf(entry);
        if (index >= 0) waiting.splice(index, 1);
        reject(new Error('Timed out waiting for ' + type));
      }, 3000);
      waiting.push(entry);
    });
  };
}

describe('online broadcast', () => {
  let app: Awaited<ReturnType<typeof createServer>> | undefined;
  let address = '';
  let sockets: WebSocket[] = [];
  const users = new Map([
    ['alice', { id: 1, name: 'Alice' }],
    ['bob', { id: 2, name: 'Bob' }],
    ['carol', { id: 3, name: 'Carol' }],
  ]);
  const getCurrentUser = vi.fn(async (token: string) => {
    const user = users.get(token);
    if (!user) throw new BackendError(401);
    return user;
  });
  const start = async () => {
    const pool = { query: vi.fn() } as unknown as Pool;
    app = await createServer(config, pool, { getCurrentUser, health: vi.fn() } as never);
    address = await app.listen({ host: '127.0.0.1', port: 0 });
  };
  const connect = async (token: string) => {
    const socket = new WebSocket(address.replace('http:', 'ws:') + '/chat/broadcast/ws');
    sockets.push(socket);
    const next = inbox(socket);
    await new Promise<void>((resolve, reject) => { socket.once('open', resolve); socket.once('error', reject); });
    socket.send(JSON.stringify({ type: 'authenticate', access_token: token }));
    await next('authenticated');
    return { socket, next };
  };
  const post = (body: string, id = 'request-1', token = 'alice') => app!.inject({
    method: 'POST', url: '/chat/broadcast/messages',
    headers: { authorization: 'Bearer ' + token }, payload: { client_message_id: id, body },
  });

  afterEach(async () => {
    sockets.forEach((socket) => socket.terminate());
    sockets = [];
    await app?.close();
    app = undefined;
    users.set('bob', { id: 2, name: 'Bob' });
    vi.clearAllMocks();
  });

  it('counts unique accounts, fans out to each connection and deduplicates concurrent retries', async () => {
    await start();
    const alice = await connect('alice');
    const bob = await connect('bob');
    const bobTab = await connect('bob');
    expect(await bobTab.next('presence')).toMatchObject({ online_count: 2 });
    const [first, retry] = await Promise.all([post('Hello'), post('Hello')]);
    expect([first.statusCode, retry.statusCode].sort()).toEqual([200, 201]);
    const message = first.json().message;
    expect(message).toMatchObject({ sender_user_id: 1, sender_name: 'Alice', body: 'Hello', recipient_count: 1 });
    expect(retry.json().message.id).toBe(message.id);
    for (const client of [alice, bob, bobTab]) expect((await client.next('broadcast_message')).message?.id).toBe(message.id);
    expect((await post('Different')).statusCode).toBe(409);
  });

  it('does not deliver to revoked or disconnected accounts or replay old messages', async () => {
    await start();
    const alice = await connect('alice');
    const bob = await connect('bob');
    expect((await post('Before', 'before')).statusCode).toBe(201);
    expect((await bob.next('broadcast_message')).message?.body).toBe('Before');
    users.delete('bob');
    expect((await post('Hello')).statusCode).toBe(409);
    expect(await bob.next('error')).toMatchObject({ type: 'error' });
    const carol = await connect('carol');
    expect((await post('New', 'request-2')).statusCode).toBe(201);
    expect((await carol.next('broadcast_message')).message?.body).toBe('New');
    let disconnected = false;
    alice.socket.on('message', (raw) => {
      const event = JSON.parse(raw.toString()) as Event;
      if (event.type === 'presence' && event.online_count === 1) disconnected = true;
    });
    carol.socket.terminate();
    await vi.waitFor(() => expect(disconnected).toBe(true));
    expect((await post('After disconnect', 'request-3')).statusCode).toBe(409);
  });

  it('validates input, requires a connected sender and enforces the rate limit without charging retries', async () => {
    await start();
    await connect('bob');
    expect((await post('Hello')).statusCode).toBe(409);
    const alice = await connect('alice');
    expect((await post('   ')).statusCode).toBe(422);
    expect((await post('x'.repeat(4001))).statusCode).toBe(422);
    expect((await post('Hello', 'bad', 'invalid')).statusCode).toBe(401);
    // The failed no-recipient attempt is counted as a new attempt.
    for (let i = 0; i < 9; i++) expect((await post('Hello', 'limit-' + i)).statusCode).toBe(201);
    expect((await post('Hello', 'limit-0')).statusCode).toBe(200);
    expect((await post('Hello', 'over-limit')).statusCode).toBe(429);
    alice.socket.terminate();
  });

  it('rejects untrusted browser origins', async () => {
    await start();
    const socket = new WebSocket(address.replace('http:', 'ws:') + '/chat/broadcast/ws', { origin: 'https://untrusted.example' });
    sockets.push(socket);
    await expect(new Promise((resolve) => socket.once('open', resolve).once('error', resolve))).resolves.toBeInstanceOf(Error);
  });

  it('allows the configured web origin to call the broadcast endpoint', async () => {
    await start();
    const response = await app!.inject({
      method: 'OPTIONS', url: '/chat/broadcast/messages',
      headers: { origin: 'http://localhost:5173', 'access-control-request-method': 'POST', 'access-control-request-headers': 'authorization,content-type' },
    });
    expect(response.headers['access-control-allow-origin']).toBe('http://localhost:5173');
    const sent = await app!.inject({
      method: 'POST', url: '/chat/broadcast/messages',
      headers: { origin: 'http://localhost:5173', authorization: 'Bearer alice' },
      payload: { client_message_id: 'cors', body: 'Hello' },
    });
    expect(sent.headers['access-control-allow-origin']).toBe('http://localhost:5173');
  });
});
