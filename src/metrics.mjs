// Métriques HTTP minimales au format texte Prometheus 0.0.4, sans dépendance.
// Comptes depuis le démarrage du processus : remis à zéro à chaque redémarrage de l'API,
// et propres à chaque réplique. Ce sont des données brutes ; le SLI se définit au TP07.
const BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5];
import { QUESTS } from './quests.mjs';
// Routes connues : l'étiquette reste bornée (pas de chemin libre fourni par le client).
// Une route d'acceptation par quête DÉFINIE dans src/quests.mjs (ensemble fini, connu au démarrage).
const ROUTES = new Set(['/healthz', '/readyz', '/metrics', '/api/world', '/api/players', '/api/players/me',
  '/api/inventory', '/api/quests', '/api/quests/welcome/accept', '/api/interactions',
  ...QUESTS.map(q => `/api/quests/${q.id}/accept`)]);

export function createMetrics(now = () => performance.now()) {
  const started = Date.now() / 1000;
  const requests = new Map();      // "method|route|status" -> nombre
  const durations = new Map();     // route -> { counts[], sum, count }
  const route = path => ROUTES.has(path) ? path : (path.startsWith('/api/') ? 'api_other' : 'static');

  function observe(method, path, status, seconds) {
    const r = route(path);
    const key = `${method}|${r}|${status}`;
    requests.set(key, (requests.get(key) || 0) + 1);
    let h = durations.get(r);
    if (!h) durations.set(r, h = { counts: BUCKETS.map(() => 0), sum: 0, count: 0 });
    BUCKETS.forEach((b, i) => { if (seconds <= b) h.counts[i]++; });
    h.sum += seconds;
    h.count++;
  }

  // Enveloppe un gestionnaire (req, res) : mesure à la fin de l'envoi de la réponse.
  function wrap(handler) {
    return (req, res) => {
      const t0 = now();
      const path = new URL(req.url, 'http://localhost').pathname;
      res.once('finish', () => observe(req.method, path, res.statusCode, (now() - t0) / 1000));
      return handler(req, res);
    };
  }

  function render({ ready, storage }) {
    const esc = v => String(v).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
    const out = [
      '# HELP guildops_http_requests_total Requêtes HTTP terminées depuis le démarrage du processus.',
      '# TYPE guildops_http_requests_total counter'];
    for (const [key, n] of [...requests].sort()) {
      const [method, r, status] = key.split('|');
      out.push(`guildops_http_requests_total{method="${esc(method)}",route="${esc(r)}",status="${status}"} ${n}`);
    }
    out.push('# HELP guildops_http_request_duration_seconds Durée de traitement côté serveur (hors réseau client).',
      '# TYPE guildops_http_request_duration_seconds histogram');
    for (const [r, h] of [...durations].sort()) {
      BUCKETS.forEach((b, i) => out.push(`guildops_http_request_duration_seconds_bucket{route="${esc(r)}",le="${b}"} ${h.counts[i]}`));
      out.push(`guildops_http_request_duration_seconds_bucket{route="${esc(r)}",le="+Inf"} ${h.count}`,
        `guildops_http_request_duration_seconds_sum{route="${esc(r)}"} ${h.sum.toFixed(6)}`,
        `guildops_http_request_duration_seconds_count{route="${esc(r)}"} ${h.count}`);
    }
    out.push('# HELP guildops_storage_ready 1 si le stockage répond au moment de la collecte, 0 sinon.',
      '# TYPE guildops_storage_ready gauge',
      `guildops_storage_ready{storage="${esc(storage)}"} ${ready ? 1 : 0}`,
      '# HELP guildops_process_start_time_seconds Démarrage du processus (epoch, secondes).',
      '# TYPE guildops_process_start_time_seconds gauge',
      `guildops_process_start_time_seconds ${started.toFixed(3)}`);
    return out.join('\n') + '\n';
  }
  return { observe, wrap, render };
}
