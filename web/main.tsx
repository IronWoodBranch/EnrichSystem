import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Sprout,
  LibraryBig,
  BookOpen,
  Dumbbell,
  CodeXml,
  Braces,
  Moon,
  Languages,
  BriefcaseBusiness,
  Guitar,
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
import { Book, Books, BookLink, LinkFields } from "./Books";

type Item = LinkFields & {
  category: string;
  description: string;
  minutes: number | null;
};
type Entry = {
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
  reading_books: {
    count: number;
    completed: number;
    reading: number;
    minutes: number;
    unknown: number;
    sessions: number;
  };
  reading_advice: { observation: string; action: string } | null;
  reading_error: string | null;
  advice: null | { focus: string; constraint: string; action: string };
  error: string;
};
type Config = { today: string; model: string; categories: string[] };

const prompts = [
  [BookOpen, "阅读", "读了哪本书？读到哪里，用了多久？"],
  [Dumbbell, "健身", "做了什么运动？可以写组数、距离和时间。"],
  [CodeXml, "编程", "写了什么功能，解决了什么问题，花了多久？"],
  [Braces, "LeetCode", "做了哪道题？可以记录题号、思路、用时。"],
  [Moon, "睡眠", "睡了多久，醒来感觉怎么样？"],
  [Languages, "语言学习", "听、说、读、写，今天练习了哪一项？"],
  [BriefcaseBusiness, "工作", "推进了什么任务，投入了多长时间？"],
  [Guitar, "吉他", "练了哪首曲子，哪一段还需要练习？"],
] as const;

function App({ config }: { config: Config }) {
  const [library, setLibrary] = useState(location.hash === "#books");
  const [hint, setHint] = useState("");
  useEffect(() => {
    const navigate = () => {
      setLibrary(location.hash === "#books");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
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
  const [books, setBooks] = useState<Book[]>([]);
  useEffect(() => {
    let active = true;
    api<Book[]>("books")
      .then((data) => {
        if (active) setBooks(data);
      })
      .catch((e) => {
        if (active) warn(e.message);
      });
    return () => {
      active = false;
    };
  }, [revision]);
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
  const reportedTotals = Object.entries(report?.facts.totals ?? {});
  return (
    <main>
      <header>
        <strong>
          <Sprout />
          LifeAgent
        </strong>
        <nav aria-label="主导航">
          <a aria-current={!library ? "page" : undefined} href="#journal">
            <NotebookPen />
            生活手记
          </a>
          <a aria-current={library ? "page" : undefined} href="#books">
            <LibraryBig />
            阅读书单
          </a>
        </nav>
        <small>
          {config.model === "mock"
            ? "演示模式 · 固定虚构数据"
            : "本地模式 · " + config.model}
        </small>
      </header>
      {library && (
        <>
          {error && <aside role="alert">{error}</aside>}
          <Books books={books} day={config.today} reload={reload} />
        </>
      )}
      <fieldset hidden={library} disabled={!!busy}>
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
                  <div className="prompts">
                    <small>今天想记些什么？点选查看提示</small>
                    <div>
                      {prompts.map(([Icon, label, question]) => (
                        <button
                          key={label}
                          type="button"
                          aria-pressed={hint === question}
                          onClick={() =>
                            setHint(hint === question ? "" : question)
                          }
                        >
                          <Icon />
                          {label}
                        </button>
                      ))}
                    </div>
                    <small aria-live="polite">
                      {hint ||
                        "可统计次数和时长，页码、组数、题号可写在描述中。"}
                    </small>
                  </div>
                  <textarea
                    aria-label="日记内容"
                    required
                    maxLength={5000}
                    placeholder="午休读了 20 分钟书，晚上健身半小时，做了两道 LeetCode…"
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
                      const saved = await api<{ book_errors: string[] }>(
                        "entries/" + editing.id,
                        "PUT",
                        {
                          version,
                          items,
                          day,
                        },
                      );
                      if (saved.book_errors.length) {
                        warn(
                          "日记已确认。" +
                            saved.book_errors.join("；") +
                            "。请到书单手动更新。",
                        );
                        window.scrollTo(0, 0);
                      }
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
                          change(i, {
                            category: e.target.value,
                            book_id: undefined,
                            book_page: undefined,
                            book_minutes: undefined,
                          })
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
                      {v.category === "阅读" && (
                        <BookLink
                          books={books}
                          item={v}
                          change={(patch) => change(i, patch)}
                        />
                      )}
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
              <small>仅统计已确认活动 · {unknown} 项时长未知</small>
              <button
                className="wide"
                disabled={!day || (!totals.length && !books.length)}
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
                  <div className="review">
                    <b>日记事实</b>
                    <p>
                      {reportedTotals.length
                        ? reportedTotals
                            .map(
                              ([c, v]) =>
                                c +
                                " " +
                                v.count +
                                " 项，已知 " +
                                v.minutes +
                                " 分钟，未知 " +
                                v.unknown +
                                " 项",
                            )
                            .join(" · ")
                        : "该时段没有已确认日记"}
                    </p>
                    <b>书单事实</b>
                    <p>
                      在读 {report.reading_books.reading} 本 · 已完成{" "}
                      {report.reading_books.completed} 本
                    </p>
                    <p>
                      所选时段已知 {report.reading_books.minutes} 分钟 ·{" "}
                      {report.reading_books.unknown} 项未知
                    </p>
                    {report.reading_advice && (
                      <p>
                        阅读评价 · {report.reading_advice.observation}，可
                        {report.reading_advice.action}。
                      </p>
                    )}
                    {report.reading_error && (
                      <p>阅读评价暂不可用（{report.reading_error}）</p>
                    )}
                  </div>
                  {advice ? (
                    <>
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
