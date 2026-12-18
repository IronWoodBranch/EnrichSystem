import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Sprout,
  Plus,
  Sparkles,
  ArrowUpRight,
  Trash2,
  Pencil,
  Target,
  Clock3,
  NotebookPen,
  X,
  Check,
} from "lucide-react";
import "./style.css";
import { api } from "./api";
import { Workouts, type Summary } from "./Workouts";

type Item = { category: string; description: string; minutes: number | null };
export type Entry = {
  id: string;
  text: string;
  items: Item[];
  day: string;
  version: number;
  confirmed: boolean;
  error?: string;
};
type Stats = {
  start: string;
  end: string;
  totals: Record<string, { minutes: number; count: number; unknown: number }>;
  goals: Record<string, { minutes: number; target: number; percent: number }>;
};
type Report = {
  facts: Stats;
  diary_stats: Pick<Stats, "totals">;
  workout_stats: Summary;
  workout_review: { observation: string; action: string } | null;
  workout_error: string | null;
  advice: null | { focus: string; constraint: string; action: string };
  error: string;
};
type Config = { today: string; model: string; categories: string[] };

function App({ config }: { config: Config }) {
  const [day, date] = useState(config.today),
    [weekly, week] = useState(false);
  const [text, write] = useState(""),
    [editing, edit] = useState<Entry | null>(null);
  const [rows, list] = useState<Entry[]>([]),
    [stats, show] = useState<Stats>();
  const [busy, setBusy] = useState(""),
    [error, warn] = useState(""),
    [report, reply] = useState<Report>();
  const [category, choose] = useState("阅读"),
    [target, aim] = useState(120);
  const [all, history] = useState(false),
    [offset, page] = useState(0),
    [revision, refresh] = useState(0);
  const [offer, setOffer] = useState<Entry>();
  const query = "?day=" + day + "&weekly=" + weekly;
  useEffect(() => {
    let active = true;
    show(undefined);
    reply(undefined);
    list([]);
    if (day)
      api<Stats>("stats" + query)
        .then(async (s) => {
          const filter = all ? "" : "&start=" + s.start + "&end=" + s.end;
          const data = await api<Entry[]>("entries?offset=" + offset + filter);
          if (active) {
            show(s);
            list(data);
          }
        })
        .catch((e) => {
          if (active) warn(e.message);
        });
    return () => {
      active = false;
    };
  }, [query, all, offset, revision]);

  async function run(label: string, fn: () => Promise<void>) {
    warn("");
    setBusy(label);
    try {
      await fn();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  function reload() {
    page(0);
    refresh((n) => n + 1);
  }
  const blank = (): Item => ({
    category: "生活",
    description: "",
    minutes: null,
  });
  function open(row: Entry) {
    edit({ ...row, items: row.items.length ? row.items : [blank()] });
    window.scrollTo(0, 0);
  }
  function change(index: number, patch: Partial<Item>) {
    if (editing)
      edit({
        ...editing,
        items: editing.items.map((x, i) =>
          index === i ? { ...x, ...patch } : x,
        ),
      });
  }
  const options = config.categories.map((c) => <option key={c}>{c}</option>);
  const totals = Object.entries(stats?.totals ?? {});
  const minutes = totals.reduce((s, [, v]) => s + v.minutes, 0);
  const unknown = totals.reduce((s, [, v]) => s + v.unknown, 0);
  const advice = report?.advice;
  return (
    <main>
      <header>
        <strong>
          <Sprout />
          LifeAgent
        </strong>
        <small>
          {config.model === "mock"
            ? "演示模式 · 固定虚构数据"
            : "本地模式 · " + config.model}
        </small>
      </header>
      <fieldset disabled={!!busy}>
        <section className="hero">
          <div>
            <small>生活手记　/　{weekly ? "本周视图" : "单日视图"}</small>
            <h1>今天，过得怎么样？</h1>
          </div>
          <input
            type="date"
            aria-label="查看日期"
            value={day}
            onChange={(e) => {
              setOffer(undefined);
              date(e.target.value);
              page(0);
            }}
          />
        </section>
        {busy && <aside role="status">{busy}…</aside>}
        {error && <aside role="alert">{error}</aside>}
        <div className="grid">
          <div>
            <article>
              <h2>
                <NotebookPen />
                {editing
                  ? editing.confirmed
                    ? "修改记录"
                    : "核对提取结果"
                  : "记一笔"}
              </h2>
              {!editing ? (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    run("正在提取，请稍候", async () => {
                      const row = await api<Entry>("entries", "POST", {
                        day,
                        text,
                      });
                      write("");
                      open(row);
                      reload();
                    });
                  }}
                >
                  <textarea
                    required
                    maxLength={5000}
                    placeholder="例如，午休读了 20 分钟书，晚上练了半小时吉他…"
                    value={text}
                    onChange={(e) => write(e.target.value)}
                  />
                  <footer>
                    <small>记录到 {day}</small>
                    <button disabled={!day || !text.trim()}>
                      <Sparkles />
                      提取活动
                    </button>
                  </footer>
                </form>
              ) : (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    run("保存中", async () => {
                      const { version, items, day } = editing;
                      await api("entries/" + editing.id, "PUT", {
                        version,
                        items,
                        day,
                      });
                      setOffer(
                        items.some((i) => i.category === "运动")
                          ? { ...editing, confirmed: true }
                          : undefined,
                      );
                      date(day);
                      edit(null);
                      reload();
                    });
                  }}
                >
                  <p className="quote">{editing.text}</p>
                  {editing.error && (
                    <p>未能提取（{editing.error}），原文已保存。请手动填写。</p>
                  )}
                  <label>
                    归属日期{" "}
                    <input
                      required
                      type="date"
                      value={editing.day}
                      onChange={(e) =>
                        edit({ ...editing, day: e.target.value })
                      }
                    />
                  </label>
                  {editing.items.map((v, i) => (
                    <div className="item" key={i}>
                      <select
                        aria-label="类别"
                        value={v.category}
                        onChange={(e) =>
                          change(i, { category: e.target.value })
                        }
                      >
                        {options}
                      </select>
                      <input
                        aria-label="分钟"
                        type="number"
                        min="0"
                        max="1440"
                        placeholder="分钟（可空）"
                        value={v.minutes ?? ""}
                        onChange={(e) =>
                          change(i, {
                            minutes:
                              e.target.value === ""
                                ? null
                                : Number(e.target.value),
                          })
                        }
                      />
                      <button
                        type="button"
                        className="icon"
                        aria-label="移除活动"
                        disabled={editing.items.length === 1}
                        onClick={() =>
                          edit({
                            ...editing,
                            items: editing.items.filter((_, j) => i !== j),
                          })
                        }
                      >
                        <X />
                      </button>
                      <input
                        required
                        maxLength={1000}
                        aria-label="描述"
                        placeholder="活动描述"
                        value={v.description}
                        onChange={(e) =>
                          change(i, { description: e.target.value })
                        }
                      />
                    </div>
                  ))}
                  <button
                    type="button"
                    className="ghost"
                    onClick={() =>
                      edit({ ...editing, items: [...editing.items, blank()] })
                    }
                  >
                    <Plus />
                    添加活动
                  </button>
                  <footer>
                    <button
                      type="button"
                      className="ghost"
                      onClick={() => edit(null)}
                    >
                      关闭
                    </button>
                    <button>
                      <Check />
                      确认保存
                    </button>
                  </footer>
                </form>
              )}
            </article>
            <Workouts
              day={day}
              revision={revision}
              offer={offer}
              dismiss={() => setOffer(undefined)}
              entries={rows}
              saved={(d) => {
                date(d);
                reload();
              }}
            />
            <article>
              <footer>
                <h2>生活记录</h2>
                <button
                  className="ghost"
                  onClick={() => {
                    history(!all);
                    page(0);
                  }}
                >
                  {all ? "返回所选时段" : "全部历史"}
                  <ArrowUpRight />
                </button>
              </footer>
              {!rows.length && <p>暂无记录，写下这一天的第一件事吧。</p>}
              {rows.map((r) => (
                <div key={r.id} className="row">
                  <footer>
                    <small>
                      {r.day}　{r.confirmed ? "已确认" : "待核对"}
                    </small>
                    <div className="actions">
                      <button
                        className="icon"
                        disabled={!!editing}
                        aria-label="编辑"
                        onClick={() => open(r)}
                      >
                        <Pencil />
                      </button>
                      <button
                        className="icon"
                        disabled={!!editing}
                        aria-label="删除"
                        onClick={() =>
                          confirm("永久删除原文及活动？") &&
                          run("删除中", async () => {
                            await api(
                              "entries/" + r.id + "?version=" + r.version,
                              "DELETE",
                            );
                            if (offer?.id === r.id) setOffer(undefined);
                            reload();
                          })
                        }
                      >
                        <Trash2 />
                      </button>
                    </div>
                  </footer>
                  <p>{r.text}</p>
                  {r.items.map((v, i) => (
                    <p key={i}>
                      <b>{v.category}</b> {v.description} ·{" "}
                      {v.minutes ?? "未知"} 分钟
                    </p>
                  ))}
                </div>
              ))}
              <footer>
                {offset > 0 && (
                  <button onClick={() => page(offset - 50)}>上一页</button>
                )}
                {rows.length === 50 && (
                  <button onClick={() => page(offset + 50)}>下一页</button>
                )}
              </footer>
            </article>
          </div>
          <div>
            <article className="summary">
              <footer>
                <h2>
                  <Clock3 />
                  时间概览
                </h2>
                <div className="switch">
                  {["日", "周"].map((label, i) => (
                    <button
                      key={label}
                      className={weekly === !!i ? "on" : "ghost"}
                      onClick={() => {
                        week(!!i);
                        page(0);
                      }}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </footer>
              <small>
                {stats?.start} {weekly && " — " + stats?.end}
              </small>
              <div className="number">
                {minutes} <small>已知分钟</small>
              </div>
              {totals.map(([c, v]) => (
                <div key={c}>
                  <footer>
                    <span>
                      {c} · {v.count} 项
                    </span>
                    {v.minutes} 分钟
                  </footer>
                  <progress value={v.minutes} max={minutes || 1} />
                </div>
              ))}
              <small>
                运动仅统计训练，其他取自已确认日记 · {unknown} 项时长未知
              </small>
              <button
                className="wide"
                disabled={!totals.length}
                onClick={() =>
                  run("生成反馈中", async () =>
                    reply(await api<Report>("feedback" + query, "POST")),
                  )
                }
              >
                <Sparkles />
                生成{weekly ? "每周" : "每日"}反馈
              </button>
              {report && (
                <div>
                  <h3>日记事实</h3>
                  {Object.entries(report.diary_stats.totals).map(([c, v]) => (
                    <p key={c}>
                      {c} · {v.count} 项，已知 {v.minutes} 分钟，未知{" "}
                      {v.unknown} 项
                    </p>
                  ))}
                  {!Object.keys(report.diary_stats.totals).length && (
                    <p>暂无非运动活动</p>
                  )}
                  <h3>训练事实</h3>
                  <p>
                    {report.workout_stats.session_count} 次 ·{" "}
                    {report.workout_stats.total_minutes} 分钟 ·{" "}
                    {report.workout_stats.active_days} 天有训练记录
                  </p>
                  {report.workout_review && (
                    <p>
                      运动评价 · {report.workout_review.observation}。建议
                      {report.workout_review.action}。
                    </p>
                  )}
                  {report.workout_error && (
                    <p>运动评价暂不可用（{report.workout_error}）</p>
                  )}
                  <h3>生活安排</h3>
                  {advice ? (
                    <>
                      <p>
                        事实 · {advice.focus} 已记录{" "}
                        {report.facts.totals[advice.focus].count} 项，已知{" "}
                        {report.facts.totals[advice.focus].minutes} 分钟。
                      </p>
                      <p>
                        推测 ·{" "}
                        {advice.constraint === "信息不足"
                          ? "现有信息不足以判断原因。"
                          : "可以留意" +
                            advice.constraint +
                            "的影响，尚无法确认。"}
                      </p>
                      <p>
                        建议 · 为{advice.focus}
                        {advice.action}。
                      </p>
                    </>
                  ) : (
                    <p>反馈暂不可用（{report.error}），统计仍可查看。</p>
                  )}
                </div>
              )}
            </article>
            <article>
              <h2>
                <Target />
                每周目标
              </h2>
              <small>运动目标按训练分钟计算</small>
              {!weekly ? (
                <button
                  className="ghost"
                  onClick={() => {
                    week(true);
                    page(0);
                  }}
                >
                  查看与设置周目标 <ArrowUpRight />
                </button>
              ) : (
                <>
                  {Object.entries(stats?.goals ?? {}).map(([c, g]) => (
                    <div key={c}>
                      <footer>
                        {c} {g.minutes}/{g.target} 分 · {g.percent}%
                        <button
                          aria-label="删除目标"
                          className="icon"
                          onClick={() =>
                            run("移除目标", async () => {
                              await api("goals/" + c, "DELETE");
                              reload();
                            })
                          }
                        >
                          <Trash2 />
                        </button>
                      </footer>
                      <progress value={g.percent} max="100" />
                    </div>
                  ))}
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      run("保存目标", async () => {
                        await api("goals", "PUT", { category, target });
                        reload();
                      });
                    }}
                  >
                    <footer>
                      <select
                        aria-label="目标类别"
                        value={category}
                        onChange={(e) => choose(e.target.value)}
                      >
                        {options}
                      </select>
                      <input
                        aria-label="目标分钟"
                        type="number"
                        required
                        min="1"
                        max="10080"
                        value={target || ""}
                        onChange={(e) => aim(+e.target.value)}
                      />
                      分钟
                    </footer>
                    <button className="wide">设置或更新目标</button>
                  </form>
                </>
              )}
            </article>
          </div>
        </div>
      </fieldset>
    </main>
  );
}
const root = createRoot(document.getElementById("root")!);
api<Config>("config")
  .then((config) => root.render(<App config={config} />))
  .catch(() => root.render("无法连接 LifeAgent 服务"));
