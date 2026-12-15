import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  Clock3,
  Globe2,
  Link2,
  Plus,
  RefreshCw,
  Shuffle,
  Users,
} from "lucide-react";
import { games, joinError, messageOf } from "./api";
import type {
  CreateGameRequest,
  GamePlayerInfo,
  PaginatedLobbyResponse,
  TimeControl,
} from "./types";
import s from "./Online.module.css";

const times: TimeControl[] = ["3+0", "5+0", "10+0", "3+2", "unlimited"];
const pageSize = 6;
const dates = new Intl.DateTimeFormat("uk-UA", {
  day: "2-digit",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
});
export function Join({ code }: { code: string }) {
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const request = useRef<ReturnType<typeof games.invite> | null>(null);
  useEffect(() => {
    let active = true;
    // Reuse the same POST when StrictMode replays the effect.
    request.current ??= games.invite(code);
    request.current
      .then((game) => {
        if (active) navigate("/game/" + game.id, { replace: true });
      })
      .catch((e) => {
        if (active) setError(joinError(e));
      });
    return () => {
      active = false;
    };
  }, [code, navigate]);
  return (
    <section className={s.center}>
      <h2>{error || "Приєднуємося до гри…"}</h2>
      <Link to="/lobby">До лобі</Link>
    </section>
  );
}

export function Lobby({
  user,
  signIn,
}: {
  user?: GamePlayerInfo;
  signIn: () => void;
}) {
  const navigate = useNavigate();
  const [time, setTime] = useState<TimeControl>("5+0");
  const [color, setColor] = useState<CreateGameRequest["color"]>("random");
  const [isPublic, setPublic] = useState(true);
  const [offset, setOffset] = useState(0);
  const [version, refresh] = useState(0);
  const [rooms, setRooms] = useState<PaginatedLobbyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState("");
  const [code, setCode] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let inFlight = false;
    async function load() {
      if (inFlight) return;
      inFlight = true;
      try {
        const data = await games.lobby(
          pageSize,
          offset,
          AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
        );
        if (controller.signal.aborted) return;
        if (offset > 0 && data.total <= offset)
          setOffset(Math.max(0, offset - pageSize));
        else {
          setRooms(data);
          setError("");
        }
      } catch (e) {
        if (!controller.signal.aborted) setError(messageOf(e));
      } finally {
        inFlight = false;
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void load();
    const timer = window.setInterval(() => {
      if (!document.hidden) void load();
    }, 15000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [version, offset]);
  async function enter(id?: string) {
    if (!user) {
      signIn();
      return;
    }
    if (busy) return;
    setBusy(id ?? "create");
    setActionError("");
    try {
      const game = id
        ? await games.join(id)
        : await games.create({
            time_control: time,
            color,
            is_public: isPublic,
          });
      navigate("/game/" + game.id);
    } catch (e) {
      setActionError(id ? joinError(e) : messageOf(e));
      refresh((v) => v + 1);
      setBusy("");
    }
  }
  function changePage(next: number) {
    setLoading(true);
    setOffset(next);
    refresh((v) => v + 1);
  }
  return (
    <>
      <div className={s.intro}>
        <div>
          <p className={s.kicker}>
            <span /> Гра онлайн
          </p>
          <h1>Шахове лобі</h1>
        </div>
        <form
          className={s.code}
          onSubmit={(event) => {
            event.preventDefault();
            const invite = code
              .trim()
              .split(/[?#]/)[0]
              .split("/")
              .filter(Boolean)
              .at(-1);
            if (invite && /^[\w-]+$/.test(invite)) navigate("/join/" + invite);
            else setActionError("Введіть код або посилання на гру.");
          }}
        >
          <Link2 size={19} />
          <input
            aria-label="Код або посилання"
            placeholder="Код або посилання"
            value={code}
            required
            onChange={(event) => setCode(event.target.value)}
          />
          <button>Увійти в гру</button>
        </form>
      </div>
      {actionError && (
        <p className={s.alert} role="alert">
          {actionError}
        </p>
      )}
      <div className={s.layout}>
        <section className={s.create}>
          <div className={s.banner}>
            <h2>Нова гра</h2>
            <p>Налаштуйте партію</p>
          </div>
          <div className={s.settings}>
            <fieldset>
              <legend>Контроль часу</legend>
              <div className={s.options}>
                {times.map((value) => (
                  <button
                    key={value}
                    aria-pressed={value === time}
                    title={value === "unlimited" ? "Без обмежень" : value}
                    onClick={() => setTime(value)}
                  >
                    {value === "unlimited" ? "∞" : value}
                  </button>
                ))}
              </div>
            </fieldset>
            <fieldset>
              <legend>Ваш колір</legend>
              <div className={s.options}>
                {(["white", "random", "black"] as const).map((value) => (
                  <button
                    key={value}
                    aria-pressed={value === color}
                    onClick={() => setColor(value)}
                  >
                    {value === "random" ? (
                      <Shuffle size={17} />
                    ) : (
                      <i className={s[value]} />
                    )}
                    {
                      { white: "Білі", black: "Чорні", random: "Випадково" }[
                        value
                      ]
                    }
                  </button>
                ))}
              </div>
            </fieldset>
            <fieldset>
              <legend>Видимість</legend>
              <div className={s.options}>
                <button aria-pressed={isPublic} onClick={() => setPublic(true)}>
                  <Globe2 size={16} />
                  Публічна
                </button>
                <button
                  aria-pressed={!isPublic}
                  onClick={() => setPublic(false)}
                >
                  <Link2 size={16} />
                  За посиланням
                </button>
              </div>
            </fieldset>
            <button
              className={s.primary}
              disabled={!!busy}
              onClick={() => enter()}
            >
              <Plus size={19} />
              {busy === "create" ? "Створюємо…" : "Створити гру"}
            </button>
          </div>
        </section>
        <section className={s.rooms} aria-busy={loading}>
          <div className={s.sectionTitle}>
            <h2>Відкриті кімнати</h2>
            <span>{rooms?.total ?? 0}</span>
            <button
              aria-label="Оновити список"
              title="Оновити список"
              onClick={() => changePage(offset)}
              disabled={loading}
            >
              <RefreshCw size={18} />
            </button>
          </div>
          {error ? (
            <p role="alert" className={s.alert}>
              {error}
            </p>
          ) : loading ? (
            <p className={s.empty}>Завантаження…</p>
          ) : rooms?.items.length ? (
            <ul>
              {rooms.items.map((room) => {
                const mine = user && room.creator?.id === user.id;
                return (
                  <li key={room.id}>
                    <div className={s.identity}>
                      <b>{room.creator?.username ?? "Гравець"}</b>
                      <time dateTime={room.created_at}>
                        {dates.format(new Date(room.created_at))}
                      </time>
                    </div>
                    <span>
                      <Clock3 size={15} />
                      {room.time_control === "unlimited"
                        ? "∞"
                        : (room.time_control ?? "∞")}
                    </span>
                    <span>
                      <i className={s[room.available_color]} />
                      {room.available_color === "white" ? "Білі" : "Чорні"}
                    </span>
                    <button
                      className={s.secondary}
                      disabled={!!busy}
                      onClick={() =>
                        mine ? navigate("/game/" + room.id) : enter(room.id)
                      }
                    >
                      {mine ? "До кімнати" : "Приєднатися"}
                    </button>
                  </li>
                );
              })}
            </ul>
          ) : (
            <div className={s.empty}>
              <Users size={36} />
              <h3>Поки немає відкритих кімнат</h3>
              <p>Створіть публічну гру, щоб запросити суперника.</p>
            </div>
          )}
          {rooms && rooms.total > pageSize && (
            <nav aria-label="Сторінки лобі">
              <button
                aria-label="Попередня"
                disabled={!offset || loading}
                onClick={() => changePage(offset - pageSize)}
              >
                <ChevronLeft />
              </button>
              {offset / pageSize + 1} / {Math.ceil(rooms.total / pageSize)}
              <button
                aria-label="Наступна"
                disabled={offset + pageSize >= rooms.total || loading}
                onClick={() => changePage(offset + pageSize)}
              >
                <ChevronRight />
              </button>
            </nav>
          )}
        </section>
      </div>
    </>
  );
}
