import React, { useEffect, useState } from "react";
import { CalendarDays, Layers, Plus, Trash2 } from "lucide-react";
import { api, extractApiError } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import type { WorkshopEvent } from "@/types";
import { EmptyState } from "@/components/common/EmptyState";

export const EventsPage: React.FC = () => {
  const { notify } = useToast();
  const [events, setEvents] = useState<WorkshopEvent[]>([]);
  const [loading, setLoading] = useState(true);

  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState("Workshop");
  const [description, setDescription] = useState("");
  const [initialPhase, setInitialPhase] = useState("Phase 1");

  const [phaseInputs, setPhaseInputs] = useState<Record<string, string>>({});

  const loadEvents = () => {
    setLoading(true);
    api
      .get<WorkshopEvent[]>("/events")
      .then((res) => setEvents(res.data))
      .catch((err) => notify("Failed to load events", extractApiError(err), "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadEvents();
  }, []);

  const handleCreateEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/events", {
        title,
        event_type: eventType,
        description: description || null,
        initial_phase_name: initialPhase || null,
      });
      setTitle("");
      setDescription("");
      notify("Event created", "You can now upload feedback for this workshop.", "success");
      loadEvents();
    } catch (err) {
      notify("Could not create event", extractApiError(err), "error");
    }
  };

  const handleAddPhase = async (eventId: string, currentCount: number) => {
    const name = (phaseInputs[eventId] || "").trim();
    if (!name) return;
    try {
      await api.post(`/events/${eventId}/phases`, {
        phase_name: name,
        phase_order: currentCount + 1,
      });
      setPhaseInputs((prev) => ({ ...prev, [eventId]: "" }));
      notify("Phase added", name, "success");
      loadEvents();
    } catch (err) {
      notify("Failed to add phase", extractApiError(err), "error");
    }
  };

  const handleDeleteEvent = async (eventId: string) => {
    try {
      await api.delete(`/events/${eventId}`);
      notify("Event deleted", undefined, "info");
      loadEvents();
    } catch (err) {
      notify("Delete failed", extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold">My Events &amp; Phases</h1>
        <p className="text-sm text-[#5B7083] dark:text-[#5EEAD4]/80 mt-1">
          Organize workshops, seminars, and multi-phase training programs before uploading feedback datasets.
        </p>
      </div>

      {/* Create Event Form */}
      <form onSubmit={handleCreateEvent} className="dashboard-card p-6 grid sm:grid-cols-2 lg:grid-cols-5 gap-4 items-end">
        <div className="lg:col-span-2">
          <label className="block text-xs font-semibold mb-1.5">Event / Workshop Title</label>
          <input
            type="text"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Generative AI Hands-On Bootcamp"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1.5">Event Type</label>
          <select
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          >
            <option>Workshop</option>
            <option>Seminar</option>
            <option>Training Program</option>
            <option>Bootcamp</option>
            <option>Faculty Development</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold mb-1.5">Initial Phase</label>
          <input
            type="text"
            value={initialPhase}
            onChange={(e) => setInitialPhase(e.target.value)}
            placeholder="Phase 1"
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-sm"
          />
        </div>
        <button
          type="submit"
          className="px-4 py-2.5 rounded-xl bg-electric-gradient text-white font-semibold text-sm flex items-center justify-center gap-2"
        >
          <Plus className="w-4 h-4" /> Create Event
        </button>
      </form>

      {/* Event List */}
      {!loading && events.length === 0 ? (
        <EmptyState
          icon={CalendarDays}
          title="No Events Created Yet"
          description="Create your first workshop or training event above, or create one directly during file upload."
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {events.map((ev) => (
            <div key={ev.event_id} className="dashboard-card p-6 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-[#0D9488]/15 text-[#0D9488]">
                    {ev.event_type}
                  </span>
                  <h3 className="text-lg font-bold mt-2">{ev.title}</h3>
                  {ev.description && <p className="text-xs text-[#5B7083] mt-1">{ev.description}</p>}
                </div>
                <button
                  onClick={() => handleDeleteEvent(ev.event_id)}
                  title="Delete event"
                  className="p-2 rounded-lg text-[#5B7083] hover:text-[#E35D6A] hover:bg-red-50 dark:hover:bg-red-950/30"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>

              <div>
                <p className="text-xs font-semibold text-[#5B7083] flex items-center gap-1.5 mb-2">
                  <Layers className="w-3.5 h-3.5" /> Phases ({ev.phases.length})
                </p>
                <div className="flex flex-wrap gap-2 mb-3">
                  {ev.phases.map((p) => (
                    <span
                      key={p.phase_id}
                      className="text-xs px-3 py-1 rounded-full bg-[#F4FCFA] dark:bg-[#071615] border border-[#D4EDE8] dark:border-[#1B423F]"
                    >
                      {p.phase_order}. {p.phase_name}
                    </span>
                  ))}
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={phaseInputs[ev.event_id] || ""}
                    onChange={(e) => setPhaseInputs((prev) => ({ ...prev, [ev.event_id]: e.target.value }))}
                    placeholder="Add phase (e.g., Phase 2)"
                    className="flex-1 px-3 py-1.5 rounded-lg border border-[#D4EDE8] dark:border-[#1B423F] bg-[#F4FCFA] dark:bg-[#071615] text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => handleAddPhase(ev.event_id, ev.phases.length)}
                    className="px-3 py-1.5 rounded-lg bg-[#0B5550] text-white text-xs font-semibold"
                  >
                    Add
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
