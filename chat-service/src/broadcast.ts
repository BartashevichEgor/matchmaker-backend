import { randomUUID } from 'node:crypto';
import { z } from 'zod';
import type { FastifyInstance } from 'fastify';
import type { WebSocket } from 'ws';
import { BackendError } from './backend-client.js';

type User = { id: number; username: string };
type Backend = { getCurrentUser(token: string): Promise<User> };
type Peer = { socket: WebSocket; token: string; user: User; alive: boolean };
type Message = { id: string; sender_user_id: number; sender_name: string; client_message_id: string; body: string; created_at: string; recipient_count: number };
const authenticate = z.object({ type: z.literal('authenticate'), access_token: z.string().min(1).max(4096) }).strict();
const messageBody = z.object({ client_message_id: z.string().min(1).max(128), body: z.string().trim().min(1).max(4000) }).strict();

/** Sprint 5: live fan-out, without matches or offline delivery. State belongs to this server. */
export function registerBroadcast(app: FastifyInstance, backend: Backend, allowedOrigins: string[]) {
  const peers = new Set<Peer>();
  const receipts = new Map<string, { message: Message; at: number }>();
  const rates = new Map<number, number[]>();
  let queue: Promise<unknown> = Promise.resolve();
  const emit = (socket: WebSocket, event: unknown) => {
    if (socket.readyState !== socket.OPEN) return false;
    if (socket.bufferedAmount > 1_000_000) { socket.close(1013, 'slow_consumer'); return false; }
    socket.send(JSON.stringify(event));
    return true;
  };
  const onlineCount = () => new Set([...peers].filter(p => p.socket.readyState === p.socket.OPEN).map(p => p.user.id)).size;
  const presence = () => { for (const peer of peers) emit(peer.socket, { type: 'presence', online_count: onlineCount() }); };
  const remove = (peer: Peer) => { if (peers.delete(peer)) presence(); };
  const closeInvalid = (peer: Peer, cause: unknown) => {
    remove(peer);
    const status = cause instanceof BackendError ? cause.status : 503;
    emit(peer.socket, { type: 'error', code: status === 401 ? 'unauthorized' : status === 403 ? 'forbidden' : 'unavailable' });
    peer.socket.close(status === 401 ? 4401 : status === 403 ? 4403 : 1011);
  };

  app.get('/chat/broadcast/ws', {
    websocket: true,
    preHandler: async (request, reply) => {
      if (request.headers.origin && !allowedOrigins.includes(request.headers.origin)) return reply.code(403).send({ error: 'forbidden' });
    },
  }, socket => {
    let peer: Peer | undefined;
    let authenticating = false;
    const timeout = setTimeout(() => socket.close(4401, 'unauthorized'), 5000);
    timeout.unref();
    const cleanup = () => { clearTimeout(timeout); if (peer) remove(peer); };
    socket.on('close', cleanup);
    socket.on('error', cleanup);
    socket.on('pong', () => { if (peer) peer.alive = true; });
    socket.on('message', (raw, binary) => {
      if (peer || authenticating || binary || raw.toString().length > 8192) { socket.close(4400, 'invalid_message'); return; }
      authenticating = true;
      void (async () => {
        try {
          const input = authenticate.parse(JSON.parse(raw.toString()));
          const user = await backend.getCurrentUser(input.access_token);
          if (socket.readyState !== socket.OPEN) return;
          peer = { socket, token: input.access_token, user, alive: true };
          peers.add(peer);
          clearTimeout(timeout);
          emit(socket, { type: 'authenticated', user_id: user.id });
          presence();
        } catch (cause) {
          const status = cause instanceof BackendError ? cause.status : cause instanceof z.ZodError || cause instanceof SyntaxError ? 400 : 503;
          emit(socket, { type: 'error', code: status === 400 ? 'invalid_message' : status === 401 ? 'unauthorized' : status === 403 ? 'forbidden' : 'unavailable' });
          socket.close(status === 400 ? 4400 : status === 401 ? 4401 : status === 403 ? 4403 : 1011);
        }
      })();
    });
  });

  const heartbeat = setInterval(() => {
    const cutoff = Date.now() - 10 * 60_000;
    for (const [key, value] of receipts) if (value.at < cutoff) receipts.delete(key);
    for (const [id, times] of rates) if (times.every(t => t < Date.now() - 60_000)) rates.delete(id);
    for (const peer of peers) {
      if (!peer.alive) { remove(peer); peer.socket.terminate(); continue; }
      peer.alive = false;
      peer.socket.ping();
      void backend.getCurrentUser(peer.token).then(user => {
        if (user.id !== peer.user.id) throw new BackendError(403);
      }).catch(cause => closeInvalid(peer, cause));
    }
  }, 30_000);
  heartbeat.unref();
  app.addHook('onClose', async () => { clearInterval(heartbeat); for (const peer of peers) peer.socket.terminate(); peers.clear(); });

  app.post('/chat/broadcast/messages', async (request, reply) => {
    try {
      const token = /^Bearer ([^\s]+)$/.exec(request.headers.authorization ?? '')?.[1];
      if (!token) throw new BackendError(401);
      const input = messageBody.parse(request.body);
      const sender = await backend.getCurrentUser(token);
      const execute = async () => {
        const key = `${sender.id}:${input.client_message_id}`;
        const previous = receipts.get(key);
        if (previous && previous.at > Date.now() - 10 * 60_000) {
          if (previous.message.body !== input.body) return reply.code(409).send({ error: 'client_message_id_conflict' });
          return reply.send({ message: previous.message, duplicate: true });
        }
        if (![...peers].some(p => p.user.id === sender.id && p.socket.readyState === p.socket.OPEN)) return reply.code(409).send({ error: 'connect_before_sending' });
        const now = Date.now();
        const recent = (rates.get(sender.id) ?? []).filter(t => t > now - 60_000);
        if (recent.length >= 10) return reply.code(429).header('retry-after', '60').send({ error: 'rate_limited' });
        rates.set(sender.id, [...recent, now]);
        const valid = await Promise.all([...peers].map(async peer => {
          try {
            const user = await backend.getCurrentUser(peer.token);
            if (user.id !== peer.user.id) throw new BackendError(403);
            return peers.has(peer) && peer.socket.readyState === peer.socket.OPEN ? peer : undefined;
          } catch (cause) { closeInvalid(peer, cause); return undefined; }
        }));
        const targets = valid.filter((peer): peer is Peer => peer !== undefined);
        const recipientIds = new Set(targets.filter(p => p.user.id !== sender.id).map(p => p.user.id));
        if (!recipientIds.size) return reply.code(409).send({ error: 'no_online_recipients' });
        const message: Message = { id: randomUUID(), sender_user_id: sender.id, sender_name: sender.username, client_message_id: input.client_message_id, body: input.body, created_at: new Date().toISOString(), recipient_count: recipientIds.size };
        receipts.set(key, { message, at: Date.now() });
        if (receipts.size > 4096) receipts.delete(receipts.keys().next().value!);
        for (const peer of targets) emit(peer.socket, { type: 'broadcast_message', message });
        return reply.code(201).send({ message, duplicate: false });
      };
      const result = queue.then(execute);
      queue = result.catch(() => {});
      return await result;
    } catch (cause) {
      if (cause instanceof z.ZodError) return reply.code(422).send({ error: 'invalid_message' });
      const status = cause instanceof BackendError && [401, 403].includes(cause.status) ? cause.status : 503;
      return reply.code(status).send({ error: status === 401 ? 'unauthorized' : status === 403 ? 'forbidden' : 'unavailable' });
    }
  });
}
