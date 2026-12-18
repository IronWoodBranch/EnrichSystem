import React, { useEffect, useRef, useState } from "react";
import { Dumbbell, Plus, Pencil, Trash2 } from "lucide-react";
import { api } from "./api";
import type { Entry } from "./main";

const kinds = ["有氧", "力量", "其他"] as const;
type Kind = (typeof kinds)[number];
type Workout = {
  id: string;
  day: string;
  kind: Kind;
  minutes: number;
  notes: string | null;
  entry_id: string | null;
};
type Draft = Omit<Workout, "id" | "minutes"> & {
  id?: string;
  minutes: number | "";
};
export type Summary = {
  start: string;
  end: string;
  session_count: number;
  total_minutes: number;
  active_days: number;
  rest_days: number;
  by_kind: Record<Kind, { count: number; minutes: number }>;
};

type Props = {
  day: string;
  revision: number;
  entries: Entry[];
  offer?: Entry;
  dismiss: () => void;
  saved: (day: string) => void;
};

export function Workouts({
  day,
  revision,
  entries,
  offer,
  dismiss,
  saved,
}: Props) {
  const [summary, setSummary] = useState<Summary>();
  const [rows, list] = useState<Workout[]>([]);
  const [deleted, trash] = useState(false);
  const [draft, edit] = useState<Draft>();
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    let active = true;
    const query = "?day=" + day + "&weekly=true";
    list([]);
    setSummary(undefined);
    if (day)
      Promise.all([
        api<Summary>("workouts/summary" + query),
        api<Workout[]>(deleted ? "workouts/deleted" : "workouts" + query),
      ])
        .then(([s, data]) => {
          if (active) {
            setSummary(s);
            list(data);
          }
        })
        .catch((e) => {
          if (active) warn(e.message);
        });
    return () => {
      active = false;
    };
  }, [day, revision, deleted]);
  useEffect(() => {
    if (offer) panel.current?.scrollIntoView({ block: "nearest" });
  }, [offer]);
  function start(data: Draft) {
    edit(data);
    warn("");
    dismiss();
    panel.current?.scrollIntoView({ block: "start" });
  }
  function choices(sources: Entry[]) {
    return sources
      .flatMap((r) =>
        r.confirmed
          ? r.items.map((item, i) =>
              item.category === "运动" ? (
                <button
                  className="link-training"
                  key={r.id + i}
                  disabled={!!draft}
                  onClick={() =>
                    start({
                      day: r.day,
                      minutes: item.minutes || "",
                      kind: "有氧",
                      notes: "",
                      entry_id: r.id,
                    })
                  }
                >
                  <span>
                    {r.day} · {item.description} · {item.minutes ?? "未知"} 分钟
                  </span>
                  补记训练
                </button>
              ) : null,
            )
          : [],
      )
      .filter(Boolean);
  }
  const candidates = choices(entries);
  async function mutate(path: string, method: string, body?: unknown) {
    lock(true);
    warn("");
    try {
      const row = await api<Workout>(path, method, body);
      edit(undefined);
      trash(false);
      saved(method === "DELETE" ? day : row.day);
    } catch (e) {
      warn(
        (draft?.entry_id && !draft.id
          ? "日记已确认，训练未保存。"
          : "操作未完成。") + (e as Error).message,
      );
    } finally {
      lock(false);
    }
  }
  return (
    <article ref={panel} className="training">
      <fieldset disabled={busy}>
        <footer>
          <h2>
            <Dumbbell />
            健身训练
          </h2>
          <button
            disabled={!!draft || !day}
            onClick={() =>
              start({
                day,
                kind: "有氧",
                minutes: "",
                notes: "",
                entry_id: null,
              })
            }
          >
            <Plus />
            新增训练
          </button>
        </footer>
        {offer && (
          <div className="training-offer">
            <footer>
              <b>日记已确认，可按项补记</b>
              <button className="ghost" onClick={dismiss}>
                跳过
              </button>
            </footer>
            {draft && <small>请先保存或取消当前训练。</small>}
            {choices([offer])}
          </div>
        )}
        {error && <p role="alert">{error}</p>}
        {draft && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const { id, entry_id, day, minutes, kind, notes } = draft;
              const fields = {
                day,
                minutes,
                kind,
                notes: notes?.trim() || null,
              };
              if (id) mutate("workouts/" + id, "PUT", fields);
              else mutate("workouts", "POST", { ...fields, entry_id });
            }}
          >
            <b>
              {draft.id
                ? "修改训练"
                : draft.entry_id
                  ? "从日记补记"
                  : "记录训练"}
            </b>
            <div className="training-inputs">
              <label>
                训练日期
                <input
                  required
                  type="date"
                  value={draft.day}
                  onChange={(e) => edit({ ...draft, day: e.target.value })}
                />
              </label>
              <label>
                类型
                <select
                  value={draft.kind}
                  onChange={(e) =>
                    edit({ ...draft, kind: e.target.value as Kind })
                  }
                >
                  {kinds.map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <label>
                训练分钟
                <input
                  required
                  type="number"
                  min={1}
                  max={1440}
                  value={draft.minutes}
                  onChange={(e) =>
                    edit({
                      ...draft,
                      minutes:
                        e.target.value === "" ? "" : Number(e.target.value),
                    })
                  }
                />
              </label>
            </div>
            <label>
              备注（选填）
              <textarea
                maxLength={1000}
                placeholder="例如，跑步机快走"
                value={draft.notes ?? ""}
                onChange={(e) => edit({ ...draft, notes: e.target.value })}
              />
            </label>
            <footer>
              <button
                type="button"
                className="ghost"
                onClick={() => {
                  edit(undefined);
                  warn("");
                }}
              >
                取消
              </button>
              <button>保存训练</button>
            </footer>
          </form>
        )}
        {summary && (
          <div className="training-week">
            <small>
              所选周 · {summary.start} 至 {summary.end}
            </small>
            <p>
              <b>
                {summary.session_count} 次　{summary.total_minutes} 分钟
              </b>
            </p>
            <div className="training-kinds">
              {kinds.map((k) => (
                <div key={k}>
                  {k} · {summary.by_kind[k].count} 次<br />
                  <small>{summary.by_kind[k].minutes} 分钟</small>
                </div>
              ))}
            </div>
            <small>
              有训练 {summary.active_days} 天 · 无记录 {summary.rest_days} 天
            </small>
          </div>
        )}
        {candidates.length > 0 && (
          <details>
            <summary>从生活记录补记训练</summary>
            <small>
              显示当前历史列表中的运动项，含已补记项。可分次记录，请避免重复。
            </small>
            {candidates}
          </details>
        )}
        <footer>
          <b>{deleted ? "已删除 · 所有日期" : "本周记录"}</b>
          <button
            disabled={!!draft}
            className="ghost"
            onClick={() => {
              trash(!deleted);
              warn("");
            }}
          >
            {deleted ? "返回本周" : "已删除"}
          </button>
        </footer>
        {summary && !rows.length && (
          <small>
            {deleted ? "暂无已删除训练" : "本周暂无训练，先记一次有氧吧。"}
          </small>
        )}
        {rows.map((row) => (
          <div key={row.id} className="row">
            <footer>
              <div>
                <small>
                  {row.day} · {row.entry_id ? "日记补记" : "独立记录"}
                </small>
                <br />
                <b>
                  {row.kind} · {row.minutes} 分钟
                </b>
              </div>
              {deleted ? (
                <button
                  className="ghost"
                  onClick={() =>
                    mutate("workouts/" + row.id + "/restore", "POST")
                  }
                >
                  恢复训练
                </button>
              ) : (
                <div className="actions">
                  <button
                    disabled={!!draft}
                    aria-label="修改训练"
                    className="icon"
                    onClick={() => start(row)}
                  >
                    <Pencil />
                  </button>
                  <button
                    disabled={!!draft}
                    aria-label="删除训练"
                    className="icon"
                    onClick={() =>
                      confirm("移至已删除？可随时恢复。") &&
                      mutate("workouts/" + row.id, "DELETE")
                    }
                  >
                    <Trash2 />
                  </button>
                </div>
              )}
            </footer>
            {row.notes && <p>{row.notes}</p>}
          </div>
        ))}
      </fieldset>
    </article>
  );
}
