// Reject stale responses and avoid tight renewal loops for nearly expired tokens.
export function renewalDelay(config, now = Date.now()) {
  const remaining = Date.parse(config?.expiration) - now;
  if (config?.status !== 'ready' || !config.embed_url || !config.embed_token ||
      !config.report_id || !Number.isFinite(remaining) || remaining <= 30000) return null;
  return Math.min(2147483647, remaining - Math.min(300000, Math.floor(remaining / 2)));
}

export function watchReport({ request, report, ready, fallback, schedule = setTimeout, cancel = clearTimeout }) {
  const controller = new AbortController();
  let timer;
  let active = true;
  let current;

  function stop() {
    active = false;
    controller.abort();
    cancel(timer);
  }

  async function load() {
    try {
      const config = await request(controller.signal);
      if (!active) return;
      const delay = renewalDelay(config);
      if (delay === null) {
        stop();
        fallback(config?.web_report_url);
        return;
      }
      if (current && current.report_id === config.report_id && current.embed_url === config.embed_url) {
        await report().setAccessToken(config.embed_token);
      } else {
        ready(config);
      }
      if (!active) return;
      current = config;
      timer = schedule(load, delay);
    } catch {
      if (active) {
        stop();
        fallback();
      }
    }
  }
  load();
  return stop;
}
