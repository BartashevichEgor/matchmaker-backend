import { randomUUID } from 'node:crypto';
import type { FastifyInstance, FastifyRequest } from 'fastify';
import type { WebSocket } from 'ws';
import { z } from 'zod';
import { BackendError, type createBackendClient } from './backend-client.js';

type Backend = Pick<ReturnType<typeof createBackendClient>, 'getCurrentUser'>;
type User = Awaited<ReturnType<Backend['getCurrentUser']>>;
type Peer = { socket: WebSocket; token: string; user: User; alive: boolean };
type BroadcastMessage = {
  id: string; sender_user_id: number; sender_name: string; client_message_id: string;
  body: string; created_at: string; recipient_count: number;
};
type CachedSend = { body: string; expires: number; result: Promise<BroadcastMessage> };

const authentication = z.object({
  type: z.literal('authenticate'), access_token: z.string().min(1).max(4096),
}).strict();
const messageInput = z.object({
  client_message_id: z.string().min(1).max(128),
  body: z.string().min(1).max(4000).refine((value) => value.trim().length > 0),
}).strict();
const retryWindow = 10 * 60_000;
const rateWindow = 60_000;

function emit(socket: WebSocket, event: unknown) {
  if (socket.readyState !== socket.OPEN) return;
  if (socket.bufferedAmount > 1_000_000) { socket.close(1013, 'slow_consumer'); return; }
  try { socket.send(JSON.stringify(event)); } catch { socket.terminate(); }
}

function rejectSocket(socket: WebSocket, cause: unknown) {
  const status = cause instanceof BackendError ? cause.status : 503;
  const code = status === 401 ? 'unauthorized' : status === 403 ? 'forbidden' : 'unavailable';
  emit(socket, { type: 'error', code });
  if (socket.readyState === socket.OPEN) socket.close(status === 401 ? 4401 : status === 403 ? 4403 : 1011, code);
}

function bearer(request: FastifyRequest) {
  const match = /^Bearer ([^\s]+)$/.exec(request.headers.authorization ?? '');
  if (!match) throw new BackendError(401);
  return match[1]!;
}

// Presence and retry records belong to one chat-service process.
export function registerBroadcast(app: FastifyInstance, backend: Backend, allowedOrigins: string[]) {
  const peers = new Set<Peer>();
  const sends = new Map<string, CachedSend>();
  const attempts = new Map<number, number[]>();
  let connections = 0;
  let checking = false;

  const onlineCount = () => new Set([...peers].filter((peer) => peer.socket.readyState === peer.socket.OPEN).map((peer) => peer.user.id)).size;
  const presence = () => {
    const event = { type: 'presence', online_count: onlineCount() };
    for (const peer of peers) emit(peer.socket, event);
  };
  const validate = async (peer: Peer) => {
    try {
      const user = await backend.getCurrentUser(peer.token);
      if (user.id !== peer.user.id) throw new BackendError(403);
      return peers.has(peer) && peer.socket.readyState === peer.socket.OPEN;
    } catch (cause) {
      rejectSocket(peer.socket, cause);
      peers.delete(peer);
      return false;
    }
  };
  const validatePeers = async (snapshot: Peer[]) => {
    const valid: Peer[] = [];
    for (let offset = 0; offset < snapshot.length; offset += 10) {
      const batch = snapshot.slice(offset, offset + 10);
      const results = await Promise.all(batch.map(validate));
      batch.forEach((peer, index) => { if (results[index]) valid.push(peer); });
    }
    return valid;
  };

  app.get('/chat/broadcast/ws', {
    websocket: true,
    preHandler: async (request, reply) => {
      const origin = request.headers.origin;
      if (origin && !allowedOrigins.includes(origin)) return reply.code(403).send({ error: 'forbidden' });
    },
  }, (socket) => {
    if (connections >= 2000) { socket.close(1013, 'capacity'); return; }
    connections += 1;
    let peer: Peer | undefined;
    let received = false;
    const timeout = setTimeout(() => rejectSocket(socket, new BackendError(401)), 5000);
    timeout.unref();
    socket.on('pong', () => { if (peer) peer.alive = true; });
    socket.on('close', () => {
      clearTimeout(timeout);
      connections -= 1;
      if (peer && peers.delete(peer)) presence();
    });
    socket.on('error', () => { socket.terminate(); });
    socket.on('message', (raw, binary) => {
      if (received || binary) { socket.close(4400, 'invalid_message'); return; }
      received = true;
      let value: unknown;
      try { value = JSON.parse(raw.toString()); } catch { socket.close(4400, 'invalid_message'); return; }
      const input = authentication.safeParse(value);
      if (!input.success) { socket.close(4400, 'invalid_message'); return; }
      const token = input.data.access_token;
      void backend.getCurrentUser(token).then((user) => {
        if (socket.readyState !== socket.OPEN) return;
        if ([...peers].filter((entry) => entry.user.id === user.id).length >= 5) {
          socket.close(1013, 'capacity'); return;
        }
        clearTimeout(timeout);
        peer = { socket, token, user, alive: true };
        peers.add(peer);
        emit(socket, { type: 'authenticated' });
        presence();
      }).catch((cause: unknown) => rejectSocket(socket, cause));
    });
  });

  const heartbeat = setInterval(() => {
    for (const peer of peers) {
      if (!peer.alive) { peer.socket.terminate(); continue; }
      peer.alive = false;
      peer.socket.ping();
    }
    if (checking) return;
    checking = true;
    void validatePeers([...peers]).then(() => presence()).finally(() => { checking = false; });
  }, 30_000);
  heartbeat.unref();
  app.addHook('onClose', async () => {
    clearInterval(heartbeat);
    for (const peer of peers) peer.socket.terminate();
    peers.clear();
    sends.clear();
    attempts.clear();
  });

  app.post('/chat/broadcast/messages', async (request, reply) => {
    try {
      const input = messageInput.safeParse(request.body);
      if (!input.success) return reply.code(422).send({ error: 'invalid_request' });
      const token = bearer(request);
      const sender = await backend.getCurrentUser(token);
      const body = input.data.body.trim();
      const key = sender.id + ':' + input.data.client_message_id;
      const now = Date.now();
      for (const [id, entry] of sends) if (entry.expires <= now) sends.delete(id);
      for (const [id, times] of attempts) {
        const recent = times.filter((time) => time > now - rateWindow);
        if (recent.length) attempts.set(id, recent); else attempts.delete(id);
      }
      const cached = sends.get(key);
      if (cached) {
        if (cached.body !== body) return reply.code(409).send({ error: 'client_message_id_conflict' });
        return reply.send({ message: await cached.result });
      }
      const recent = attempts.get(sender.id) ?? [];
      if (recent.length >= 10) return reply.header('Retry-After', '60').code(429).send({ error: 'rate_limited' });
      if (sends.size >= 10000 || (!attempts.has(sender.id) && attempts.size >= 10000)) {
        return reply.code(503).send({ error: 'unavailable' });
      }
      recent.push(now);
      attempts.set(sender.id, recent);

      const result = (async (): Promise<BroadcastMessage> => {
        const valid = await validatePeers([...peers]);
        const active = valid.filter((peer) => peers.has(peer) && peer.socket.readyState === peer.socket.OPEN);
        if (!active.some((peer) => peer.user.id === sender.id)) throw new BackendError(409);
        const recipients = new Set(active.filter((peer) => peer.user.id !== sender.id).map((peer) => peer.user.id));
        if (!recipients.size) throw new BackendError(409);
        const message: BroadcastMessage = {
          id: randomUUID(), sender_user_id: sender.id, sender_name: sender.name,
          client_message_id: input.data.client_message_id, body,
          created_at: new Date().toISOString(), recipient_count: recipients.size,
        };
        for (const peer of active) emit(peer.socket, { type: 'broadcast_message', message });
        return message;
      })();
      const entry = { body, expires: now + retryWindow, result };
      sends.set(key, entry);
      try { return reply.code(201).send({ message: await result }); }
      catch (cause) { if (sends.get(key) === entry) sends.delete(key); throw cause; }
    } catch (cause) {
      const status = cause instanceof BackendError && [401, 403, 409, 429].includes(cause.status) ? cause.status : 503;
      return reply.code(status).send({ error: status === 409 ? 'no_recipients' : status === 401 ? 'unauthorized' : status === 403 ? 'forbidden' : status === 429 ? 'rate_limited' : 'unavailable' });
    }
  });
}
