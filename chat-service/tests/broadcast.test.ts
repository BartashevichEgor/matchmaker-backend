import WebSocket from 'ws';
import type { Pool } from 'pg';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BackendError } from '../src/backend-client.js';
import { loadConfig } from '../src/config.js';
import { createServer } from '../src/server.js';

const config = loadConfig({ CHAT_DATABASE_URL: 'postgresql://test:test@localhost/chat', MATCHMAKER_API_URL: 'http://localhost:8000' });
type Event = { type: string; online_count?: number; code?: string; message?: { id: string; body: string; sender_user_id: number; recipient_count: number } };

describe('online group broadcast, independent of matches', () => {
  let app: Awaited<ReturnType<typeof createServer>>;
  let url: string;
  const peers: { socket: WebSocket; events: Event[] }[] = [];
  const revoked = new Set<string>();
  const getCurrentUser = vi.fn(async (token: string) => {
    const id = Number(token.replace('token-', ''));
    if (![1, 2, 3].includes(id) || revoked.has(token)) throw new BackendError(401);
    return { id, username: ['Alina', 'Maria', 'Alex'][id - 1]! };
  });

  beforeEach(async () => {
    revoked.clear(); getCurrentUser.mockClear();
    app = await createServer(config, { query: vi.fn() } as unknown as Pool,
      { getCurrentUser, getChatAccess: vi.fn(), getChatSendAccess: vi.fn(), listMatches: vi.fn(), health: vi.fn() } as never);
    url = (await app.listen({ host: '127.0.0.1', port: 0 })).replace('http:', 'ws:') + '/chat/broadcast/ws';
  });
  afterEach(async () => { peers.splice(0).forEach(p => p.socket.terminate()); await app.close(); });
  const wait = async (condition: () => boolean) => {
    const until = Date.now() + 2000;
    while (!condition()) {
      if (Date.now() > until) throw new Error('Expected broadcast event not received');
      await new Promise(resolve => setTimeout(resolve, 5));
    }
  };
  async function connect(token: string, extra = {}) {
    const socket = new WebSocket(url);
    const events: Event[] = [];
    peers.push({ socket, events });
    socket.on('message', raw => events.push(JSON.parse(raw.toString())));
    await new Promise<void>((resolve, reject) => { socket.once('open', resolve); socket.once('error', reject); });
    socket.send(JSON.stringify({ type: 'authenticate', access_token: token, ...extra }));
    await wait(() => events.some(e => e.type === 'authenticated' || e.type === 'error'));
    return { socket, events };
  }
  const send = (body = 'Hello everyone', id = 'batch-1', token = 'token-1') => app.inject({
    method: 'POST', url: '/chat/broadcast/messages', headers: { authorization: `Bearer ${token}` },
    payload: { client_message_id: id, body },
  });

  it('sends one message to every online user, includes sender identity and counts unique users across tabs', async () => {
    const sender = await connect('token-1');
    const a = await connect('token-2');
    const b = await connect('token-2');
    const c = await connect('token-3');
    await wait(() => sender.events.some(e => e.online_count === 3));
    const result = await send();
    expect(result.statusCode).toBe(201);
    expect(result.json().message).toMatchObject({ sender_user_id: 1, sender_name: 'Alina', recipient_count: 2, body: 'Hello everyone' });
    for (const peer of [sender, a, b, c]) {
      await wait(() => peer.events.some(e => e.type === 'broadcast_message'));
      expect(peer.events.filter(e => e.type === 'broadcast_message')).toHaveLength(1);
    }
  });

  it('excludes disconnected users and does not replay messages to a user who connects later', async () => {
    const sender = await connect('token-1');
    const a = await connect('token-2');
    const offline = await connect('token-3');
    offline.socket.close();
    await wait(() => offline.socket.readyState === WebSocket.CLOSED);
    await wait(() => sender.events.at(-1)?.online_count === 2);
    expect((await send()).json().message.recipient_count).toBe(1);
    await wait(() => a.events.some(e => e.type === 'broadcast_message'));
    const later = await connect('token-3');
    expect(later.events.some(e => e.type === 'broadcast_message')).toBe(false);
  });

  it('deduplicates concurrent retries and rejects an id reused for a different text', async () => {
    await connect('token-1'); const recipient = await connect('token-2');
    const responses = await Promise.all([send(), send()]);
    expect(responses.map(r => r.statusCode).sort()).toEqual([200, 201]);
    expect(responses[0]!.json().message.id).toBe(responses[1]!.json().message.id);
    await wait(() => recipient.events.some(e => e.type === 'broadcast_message'));
    expect(recipient.events.filter(e => e.type === 'broadcast_message')).toHaveLength(1);
    expect((await send('Changed text')).statusCode).toBe(409);
  });

  it('revalidates recipients and removes a revoked online session before delivery', async () => {
    await connect('token-1'); await connect('token-2'); const revokedPeer = await connect('token-3');
    revoked.add('token-3');
    expect((await send()).json().message.recipient_count).toBe(1);
    expect(revokedPeer.events.some(e => e.type === 'broadcast_message')).toBe(false);
  });

  it('requires authentication and an active sender connection, and handles an empty online audience', async () => {
    expect((await app.inject({ method: 'POST', url: '/chat/broadcast/messages', payload: {} })).statusCode).toBe(401);
    expect((await send()).json().error).toBe('connect_before_sending');
    await connect('token-1');
    expect((await send()).json().error).toBe('no_online_recipients');
    expect((await send('   ')).statusCode).toBe(422);
    expect((await send('a'.repeat(4001))).statusCode).toBe(422);
  });

  it('rejects invalid credentials and spoofed identity in a socket authentication frame', async () => {
    expect((await connect('invalid')).events).toContainEqual({ type: 'error', code: 'unauthorized' });
    expect((await connect('token-1', { user_id: 999 })).events).toContainEqual({ type: 'error', code: 'invalid_message' });
  });

  it('limits broadcasts per user while allowing safe retries without extra sends', async () => {
    await connect('token-1'); await connect('token-2');
    for (let i = 0; i < 10; i++) expect((await send('Hello', `id-${i}`)).statusCode).toBe(201);
    expect((await send('Hello', 'id-0')).statusCode).toBe(200);
    expect((await send('Hello', 'id-11')).statusCode).toBe(429);
  });
});
