import React, { useEffect, useState, useRef } from "react";
import {
  BookOpen,
  Plus,
  Archive,
  RotateCcw,
  X,
  Search,
  Pencil,
  ChevronLeft,
  ChevronRight,
  CircleCheck,
  Trash2,
  ArrowUpDown,
} from "lucide-react";
import { api } from "./api";
import "./books.css";

type Session = { day: string; current_page: number; minutes: number | null };
type Snapshot = Omit<Session, "day"> & {
  completed: boolean;
  finished_on: string | null;
  manually_completed: boolean;
};
type Operation = {
  id: number;
  day: string;
  created_at: string;
  source: string;
  before: Snapshot;
  after: Snapshot;
};
export type Book = Snapshot & {
  id: string;
  title: string;
  total_pages: number | null;
  last_read: string | null;
  total_minutes: number | null;
  reading_days: number | null;
  notes: string;
  started_on: string;
  progress_percent: number | null;
  session_day: string | null;
};
export type LinkFields = {
  book_id?: string;
  book_page?: number;
  book_minutes?: number | null;
};
const duration = (n: number | null) => (n === null ? "时长未知" : n + " 分钟");
const state = (v: Snapshot) =>
  !v.completed ? "在读" : v.manually_completed ? "手动完成" : "已完成";

export function BookLink({
  books,
  item,
  change,
}: {
  books: Book[];
  item: LinkFields & { minutes: number | null };
  change: (patch: LinkFields) => void;
}) {
  const selected = books.find((b) => b.id === item.book_id);
  return (
    <div className="link-book">
      <label>
        同步到书单
        <select
          value={item.book_id ?? ""}
          onChange={(e) => {
            const b = books.find((x) => x.id === e.target.value);
            change({
              book_id: b?.id,
              book_page: undefined,
              book_minutes: b ? item.minutes : undefined,
            });
          }}
        >
          <option value="">仅保存日记</option>
          {books.map((b) => (
            <option key={b.id} value={b.id}>
              {b.title} · {pageText(b)}
            </option>
          ))}
        </select>
      </label>
      {item.book_id && !selected && <small>所选书已不可用，请重新选择。</small>}
      {selected && (
        <>
          <div className="book-fields">
            <label>
              读到第几页
              <input
                type="number"
                placeholder={
                  selected.current_page
                    ? "保持第 " + selected.current_page + " 页"
                    : "可不填"
                }
                min="0"
                max={selected.total_pages ?? 2147483647}
                value={item.book_page ?? ""}
                onChange={(e) =>
                  change({
                    book_page:
                      e.target.value === "" ? undefined : +e.target.value,
                  })
                }
              />
            </label>
            <label>
              书单当日分钟
              <input
                type="number"
                min="0"
                max="1440"
                placeholder="未知"
                value={item.book_minutes ?? ""}
                onChange={(e) =>
                  change({
                    book_minutes:
                      e.target.value === "" ? null : +e.target.value,
                  })
                }
              />
            </label>
          </div>
          <small>确认后覆盖该书当日记录。书单分钟不计入日记统计。</small>
        </>
      )}
    </div>
  );
}

function Details({ book }: { book: Book }) {
  const [data, set] = useState<[Session[], Operation[]]>();
  const [error, warn] = useState("");
  useEffect(() => {
    const path = "books/" + book.id;
    Promise.all([
      api<Session[]>(path + "/sessions"),
      api<Operation[]>(path + "/history"),
    ])
      .then(set)
      .catch((e) => warn(e.message));
  }, [book.id]);
  const describe = (v: Snapshot) =>
    [
      v.current_page ? v.current_page + " 页" : "未记页码",
      duration(v.minutes),
      state(v),
      v.finished_on,
    ]
      .filter(Boolean)
      .join(" · ");
  return (
    <div className="book-panel">
      <small>
        开始 {book.started_on}　结束 {book.finished_on ?? "—"}
      </small>
      {book.notes && <p>{book.notes}</p>}
      {!data ? (
        <p>{error || "读取中…"}</p>
      ) : (
        <>
          <h3>每日记录</h3>
          {data[0].length === 0 && <small>尚无记录</small>}
          {data[0].map((s) => (
            <footer key={s.day}>
              <span>{s.day}</span>
              <span>
                {s.current_page ? "第 " + s.current_page + " 页" : "未记页码"} ·{" "}
                {duration(s.minutes)}
              </span>
            </footer>
          ))}
          <h3>操作历史</h3>
          {data[1].length === 0 && <small>尚无操作</small>}
          {data[1].map((op) => (
            <div className="operation" key={op.id}>
              <b>{op.source === "manual" ? "手动" : "日记确认"}</b> 归属{" "}
              {op.day}
              <p>
                {describe(op.before)}
                <br />→ {describe(op.after)}
              </p>
              <small>{new Date(op.created_at).toLocaleString()}</small>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

type Save = (path: string, method: string, body?: unknown) => void;
function EditBook({ book, save }: { book?: Book; save: Save }) {
  const [status, setStatus] = useState("");
  const done = status === "" ? book?.completed : status === "done";
  const [finish, setFinish] = useState(book?.finished_on ?? "");
  return (
    <form
      className="book-panel"
      onSubmit={(e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget);
        const body = {
          title: f.get("title"),
          total_pages: f.get("total") ? Number(f.get("total")) : null,
          notes: f.get("notes"),
          started_on: f.get("start") || undefined,
          completed: status ? done : undefined,
          finished_on:
            done && finish && finish !== book?.finished_on ? finish : undefined,
        };
        save(book ? "books/" + book.id : "books", book ? "PUT" : "POST", body);
      }}
    >
      <label>
        书名
        <input
          name="title"
          autoFocus
          required
          maxLength={300}
          defaultValue={book?.title}
          placeholder="输入书名"
        />
      </label>
      <details open={!!book}>
        <summary>{book ? "书籍信息" : "补充页数、日期和备注（选填）"}</summary>
        <div className="book-fields">
          <label>
            总页数（选填）
            <input
              name="total"
              type="number"
              placeholder="可稍后补充"
              min={Math.max(1, book?.current_page ?? 0)}
              max={2147483647}
              defaultValue={book?.total_pages ?? ""}
            />
          </label>
          <label>
            开始日期
            <input
              type="date"
              name="start"
              required={!!book}
              defaultValue={book?.started_on}
            />
          </label>
        </div>
        {!book && <small>开始日期默认今天。</small>}
        <label>
          完成状态
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">
              {book ? state(book) + "（保持）" : "在读 · 读到末页自动完成"}
            </option>
            <option value="done">手动标记完成</option>
            <option value="reading">设为在读</option>
          </select>
        </label>
        {done && (
          <label>
            结束日期
            <input
              type="date"
              required={!!book?.completed}
              value={finish}
              onChange={(e) => setFinish(e.target.value)}
            />
          </label>
        )}
        <label>
          备注
          <textarea name="notes" maxLength={5000} defaultValue={book?.notes} />
        </label>
      </details>
      <button>{book ? "保存书籍" : "加入书单"}</button>
    </form>
  );
}

function Progress({
  book,
  day,
  save,
}: {
  book: Book;
  day: string;
  save: Save;
}) {
  const [date, setDay] = useState(day);
  const [sessions, setSessions] = useState<Session[]>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    api<Session[]>("books/" + book.id + "/sessions")
      .then(setSessions)
      .catch(() => setFailed(true));
  }, [book.id]);
  const previous = sessions?.find((s) => s.day === date);
  const pending = date !== day && !sessions;
  return (
    <form
      className="book-panel"
      onSubmit={(e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget);
        save("books/" + book.id + "/progress", "PUT", {
          day: date,
          current_page: f.get("page") ? Number(f.get("page")) : null,
          minutes: f.get("minutes") === "" ? null : Number(f.get("minutes")),
        });
      }}
    >
      <label>
        记录日期
        <input
          type="date"
          required
          value={date}
          onChange={(e) => setDay(e.target.value)}
        />
      </label>
      <div className="book-fields">
        <label>
          当前页
          <input
            type="number"
            name="page"
            min="0"
            max={book.total_pages ?? 2147483647}
            placeholder={
              book.current_page
                ? "保持第 " + book.current_page + " 页"
                : "可不填"
            }
          />
        </label>
        <label>
          当日分钟
          <input
            key={date + String(pending)}
            disabled={pending}
            type="number"
            name="minutes"
            min="0"
            max="1440"
            defaultValue={
              date === day ? (book.minutes ?? "") : (previous?.minutes ?? "")
            }
            placeholder="未知"
          />
        </label>
      </div>
      <p>
        <small>
          页码留空保持原进度。分钟填当天累计值，覆盖当日记录，留空表示未知。
        </small>
      </p>
      {pending && (
        <small>
          {failed ? "无法获取历史记录，请重新打开。" : "正在读取历史记录…"}
        </small>
      )}
      <button disabled={pending}>保存进度</button>
    </form>
  );
}

function pageText(b: Book) {
  if (b.total_pages) return b.current_page + " / " + b.total_pages + " 页";
  return b.current_page
    ? "第 " + b.current_page + " 页"
    : b.completed
      ? "已读完"
      : "未记页码";
}
type Panel =
  { mode: "new" } | { mode: "detail" | "edit" | "progress"; book: Book };
const limit = 10;

export function Books({
  books,
  day,
  reload,
}: {
  books: Book[];
  day: string;
  reload: () => void;
}) {
  const [filter, setFilter] = useState("全部");
  const [query, search] = useState("");
  const [order, sort] = useState("最近阅读");
  const [page, go] = useState(1);
  const [archive, setArchive] = useState<Book[]>([]);
  const [panel, open] = useState<Panel>();
  const [error, warn] = useState("");
  const [busy, wait] = useState(false);
  const [notice, tell] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  const deleted = filter === "已删除";
  const selected = panel && "book" in panel ? panel.book : undefined;
  const completed = books.filter((b) => b.completed).length;
  const days = (b: Book) => b.last_read || "";
  const keyword = query.trim().toLowerCase();
  const rows = (deleted ? archive : books)
    .filter(
      (b) =>
        (filter === "在读"
          ? !b.completed
          : filter === "已读完"
            ? b.completed
            : true) &&
        (b.title + " " + b.notes).toLowerCase().includes(keyword),
    )
    .sort((a, b) => {
      if (order === "书名") return a.title.localeCompare(b.title, "zh-CN");
      if (order === "累计时长")
        return (b.total_minutes ?? -1) - (a.total_minutes ?? -1);
      if (order === "开始日期") return b.started_on.localeCompare(a.started_on);
      return (
        days(b).localeCompare(days(a)) ||
        b.started_on.localeCompare(a.started_on)
      );
    });
  const pages = Math.max(1, Math.ceil(rows.length / limit));
  const current = Math.min(page, pages);
  const visible = rows.slice((current - 1) * limit, current * limit);
  useEffect(() => {
    if (!deleted) return;
    let active = true;
    api<Book[]>("books/deleted")
      .then((items) => {
        if (active) setArchive(items);
      })
      .catch((e) => {
        if (active) warn(e.message);
      });
    return () => {
      active = false;
    };
  }, [deleted, books]);
  useEffect(() => {
    if (panel) dialog.current?.showModal();
    else dialog.current?.close();
  }, [panel]);
  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => tell(""), 3000);
    return () => window.clearTimeout(timer);
  }, [notice]);
  function show(next?: Panel) {
    open(next);
    warn("");
  }
  const save: Save = async (path, method, body) => {
    wait(true);
    warn("");
    try {
      await api(path, method, body);
      if (panel?.mode === "new" || path.endsWith("/restore")) {
        search("");
        setFilter("全部");
        go(1);
      }
      tell(
        method === "DELETE"
          ? "已移至「已删除」，可随时恢复"
          : path.endsWith("/restore")
            ? "已恢复到书单"
            : panel?.mode === "new"
              ? "已加入书单"
              : "已保存",
      );
      show();
      reload();
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  };
  return (
    <section className="shelf">
      <div className="library-heading">
        <div>
          <h1>阅读书单</h1>
          <small>
            共 {books.length} 本　·　在读 {books.length - completed} 本　·　读完{" "}
            {completed} 本
          </small>
        </div>
        <button onClick={() => show({ mode: "new" })}>
          <Plus />
          添加书
        </button>
      </div>
      <article className="catalog">
        <div className="tools">
          <div className="filters">
            {["全部", "在读", "已读完", "已删除"].map((f) => (
              <button
                key={f}
                aria-pressed={filter === f}
                onClick={() => {
                  setFilter(f);
                  go(1);
                  warn("");
                }}
              >
                {f === "已删除" && <Archive />}
                {f}
              </button>
            ))}
          </div>
          <label className="find">
            <Search />
            <input
              aria-label="搜索书名或备注"
              placeholder="搜索书名或备注"
              type="search"
              value={query}
              onChange={(e) => {
                search(e.target.value);
                go(1);
              }}
            />
          </label>
          <label className="sort">
            <ArrowUpDown />
            <select
              aria-label="书单排序"
              value={order}
              onChange={(e) => {
                sort(e.target.value);
                go(1);
              }}
            >
              {["最近阅读", "开始日期", "累计时长", "书名"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
        </div>
        {error && !panel && <aside role="alert">{error}</aside>}
        {notice && (
          <div className="saved" role="status">
            <CircleCheck />
            {notice}
          </div>
        )}
        {visible.length > 0 ? (
          <>
            <div className="book-line columns" aria-hidden="true">
              <span>书名 / 状态</span>
              <span>阅读进度</span>
              <span>累计已知时长</span>
              <span>最近阅读</span>
              <span>操作</span>
            </div>
            {visible.map((b) => (
              <section className="book-line" key={b.id}>
                <button
                  className="title-cell"
                  onClick={() => show({ mode: "detail", book: b })}
                  title={b.title}
                >
                  <span className={"spine tone" + (b.id.charCodeAt(0) % 3)}>
                    <BookOpen />
                  </span>
                  <span>
                    <span className="name">{b.title}</span>
                    <small className={b.completed ? "finished" : ""}>
                      {b.completed ? "已读完" : "在读"}
                    </small>
                  </span>
                </button>
                <div className="meter">
                  <div>
                    {pageText(b)}{" "}
                    {b.progress_percent !== null && (
                      <em>{b.progress_percent}%</em>
                    )}
                  </div>
                  {b.progress_percent !== null && (
                    <progress
                      max="100"
                      aria-label={b.title}
                      value={b.progress_percent}
                    />
                  )}
                </div>
                <div className="elapsed">
                  {b.total_minutes !== null
                    ? duration(b.total_minutes)
                    : b.reading_days
                      ? "时长未知"
                      : "—"}
                  {b.reading_days && <small>{b.reading_days} 天</small>}
                </div>
                <div className="recent">
                  {b.last_read === day ? "今天" : b.last_read || "尚未记录"}
                </div>
                <div className="row-tools">
                  {deleted ? (
                    <button
                      disabled={busy}
                      onClick={() => save("books/" + b.id + "/restore", "POST")}
                    >
                      <RotateCcw />
                      恢复
                    </button>
                  ) : (
                    <>
                      <button
                        onClick={() => show({ mode: "progress", book: b })}
                      >
                        记进度
                      </button>
                      <button
                        className="ghost"
                        aria-label={"编辑 " + b.title}
                        title="编辑书籍"
                        onClick={() => show({ mode: "edit", book: b })}
                      >
                        <Pencil />
                      </button>
                    </>
                  )}
                  <button
                    className="ghost"
                    aria-label={"详情 " + b.title}
                    title="详情与历史"
                    onClick={() => show({ mode: "detail", book: b })}
                  >
                    <ChevronRight />
                  </button>
                </div>
              </section>
            ))}
          </>
        ) : (
          <div className="empty">
            <BookOpen />
            <h3>
              {keyword
                ? "没有匹配的书"
                : filter === "全部"
                  ? "从一本书开始"
                  : "这里还没有书"}
            </h3>
            {keyword ? (
              <button
                className="ghost"
                onClick={() => {
                  search("");
                  go(1);
                }}
              >
                清空搜索
              </button>
            ) : (
              filter === "全部" && <small>点击「添加书」，只填书名即可。</small>
            )}
          </div>
        )}
        <footer className="paging">
          <small>共 {rows.length} 本</small>
          {pages > 1 && (
            <div>
              <button
                className="ghost"
                aria-label="上一页"
                disabled={current <= 1}
                onClick={() => go(current - 1)}
              >
                <ChevronLeft />
              </button>
              {current} / {pages}
              <button
                className="ghost"
                aria-label="下一页"
                disabled={current >= pages}
                onClick={() => go(current + 1)}
              >
                <ChevronRight />
              </button>
            </div>
          )}
        </footer>
      </article>
      <dialog
        ref={dialog}
        aria-labelledby="dialog-title"
        onCancel={(e) => {
          e.preventDefault();
          if (!busy) show();
        }}
      >
        {panel && (
          <fieldset disabled={busy}>
            <footer>
              <h2 id="dialog-title">
                {
                  {
                    new: "添加书",
                    edit: "编辑书籍",
                    progress: "记录进度",
                    detail: "阅读详情",
                  }[panel.mode]
                }
              </h2>
              <button
                className="ghost"
                aria-label="关闭"
                onClick={() => show()}
              >
                <X />
              </button>
            </footer>
            {selected && <h3>{selected.title}</h3>}
            {error && <aside role="alert">{error}</aside>}
            {(panel.mode === "new" || panel.mode === "edit") && (
              <EditBook book={selected} save={save} />
            )}
            {panel.mode === "progress" && (
              <Progress book={panel.book} day={day} save={save} />
            )}
            {panel.mode === "detail" && <Details book={panel.book} />}
            {panel.mode === "edit" && (
              <button
                className="ghost remove"
                onClick={() => {
                  if (confirm("移除这本书？阅读记录会保留，之后可恢复。"))
                    save("books/" + panel.book.id, "DELETE");
                }}
              >
                <Trash2 />
                移除书籍
              </button>
            )}
          </fieldset>
        )}
      </dialog>
    </section>
  );
}
