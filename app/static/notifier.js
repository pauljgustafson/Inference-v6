export function makeNotifier({ mode = "poll", gameId, onUpdate, initialSince = 0 }) {
  if (mode === "sse" && "EventSource" in window) {
    return new SSENotifier({ gameId, onUpdate });
  }
  return new PollingNotifier({ gameId, onUpdate, initialSince });
}

class PollingNotifier {
  constructor({ gameId, onUpdate, initialSince = 0 }) {
    this.gameId = gameId;
    this.onUpdate = onUpdate;
    this.timer = null;
    this.since = initialSince || 0;
    this.intervalMs = 6000;
  }
  start() { this.loop(); }
  pause() { if (this.timer) { clearTimeout(this.timer); this.timer = null; } }
  resume() { if (!this.timer) this.loop(); }
  stop() { this.pause(); }
  async loop() {
    try {
      const res = await fetch(`/api/games/${this.gameId}/updates?since=${this.since}`, {
        headers: { "Accept": "application/json" }, cache: "no-store"
      });
      // DEBUG: network status
      if (res.status === 204) {
        // no change
      } else if (res.ok) { // 200
        try { console.debug('[Notifier] 200 OK'); } catch {}
        const data = await res.json();
        if ((data.version ?? 0) > this.since) {
          this.since = data.version;
          this.onUpdate(data);
        }
        if (data.next_poll_ms) this.intervalMs = data.next_poll_ms;
      } else { try { console.debug('[Notifier] HTTP', res.status); } catch {}
        this.intervalMs = Math.min(this.intervalMs * 2, 30000);
      }
    } catch (e) { try { console.debug('[Notifier] fetch error', e); } catch {}
      this.intervalMs = Math.min(this.intervalMs * 2, 30000);
    } finally {
      this.timer = setTimeout(() => this.loop(), this.intervalMs);
    }
  }
}

class SSENotifier {
  constructor({ gameId, onUpdate, initialSince = 0 }) {
    this.gameId = gameId;
    this.onUpdate = onUpdate;
    this.es = null;
  }
  start() {
    this.es = new EventSource(`/api/games/${this.gameId}/events`);
    this.es.addEventListener("message", (e) => {
      try {
        const payload = JSON.parse(e.data);
        this.onUpdate(payload);
      } catch {}
    });
  }
  pause() { this.stop(); }
  resume() { this.start(); }
  stop() { if (this.es) { this.es.close(); this.es = null; } }
}
