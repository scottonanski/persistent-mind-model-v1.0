export class Turns {
  events = new Map();
  latest = null;

  accept(event) {
    if (this.events.has(event.event_id)) return { duplicate: true };
    const previous = event.replaces_event_id && this.events.get(event.replaces_event_id);
    if (event.replaces_event_id && !previous) return { unresolved: true };
    const turn = previous ?? { id: event.event_id, dispatched: false };
    turn.final = event;
    this.events.set(event.event_id, turn);
    if (!previous) this.latest = turn;
    return { turn, correction: Boolean(previous) };
  }
}
