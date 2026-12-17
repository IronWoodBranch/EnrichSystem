import React, { useEffect, useState } from "react";
import { BookOpen, Plus, Archive, RotateCcw, ChevronDown } from "lucide-react";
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
  total_pages: number;
  notes: string;
  started_on: string;
  progress_percent: number;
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
              book_page: b?.current_page,
              book_minutes: b ? item.minutes : undefined,
            });
          }}
        >
          <option value="">仅保存日记</option>
          {books.map((b) => (
            <option key={b.id} value={b.id}>
              {b.title} · {b.current_page}/{b.total_pages} 页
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
                required
                min="0"
                max={selected.total_pages}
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
    [v.current_page + " 页", duration(v.minutes), state(v), v.finished_on]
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
                第 {s.current_page} 页 · {duration(s.minutes)}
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

type Save = (
  path: string,
  method: string,
  body?: unknown,
  selectedDay?: string,
) => void;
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
          total_pages: Number(f.get("total")),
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
          required
          maxLength={300}
          defaultValue={book?.title}
          placeholder="输入书名"
        />
      </label>
      <div className="book-fields">
        <label>
          总页数
          <input
            name="total"
            type="number"
            required
            min={Math.max(1, book?.current_page ?? 0)}
            max={2147483647}
            defaultValue={book?.total_pages}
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
      {!book && <small>开始日期留空时按配置时区取今天。</small>}
      <label>
        完成状态
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">
            {book ? state(book) + "（保持）" : "按页数自动判断"}
          </option>
          <option value="done">手动标记完成</option>
          <option value="reading">改回未完成</option>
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
  return (
    <form
      className="book-panel"
      onSubmit={(e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget);
        save(
          "books/" + book.id + "/progress",
          "PUT",
          {
            day: date,
            current_page: Number(f.get("page")),
            minutes: f.get("minutes") === "" ? null : Number(f.get("minutes")),
          },
          date,
        );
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
            max={book.total_pages}
            required
            defaultValue={book.current_page}
          />
        </label>
        <label>
          当日分钟
          <input
            key={date}
            type="number"
            name="minutes"
            min="0"
            max="1440"
            defaultValue={date === day ? (book.minutes ?? "") : ""}
            placeholder="未知"
          />
        </label>
      </div>
      <p>
        <small>补记也会更新当前页，覆盖该日快照。分钟留空表示未知。</small>
      </p>
      <button>保存进度</button>
    </form>
  );
}

export function Books({
  books,
  day,
  reload,
}: {
  books: Book[];
  day: string;
  reload: (date?: string) => void;
}) {
  const [deleted, setDeleted] = useState(false);
  const [archive, setArchive] = useState<Book[]>([]);
  const [panel, open] = useState("");
  const [error, warn] = useState("");
  const [busy, wait] = useState(false);
  useEffect(() => {
    let active = true;
    if (deleted)
      api<Book[]>("books/deleted?day=" + day)
        .then((rows) => {
          if (active) setArchive(rows);
        })
        .catch((e) => warn(e.message));
    return () => {
      active = false;
    };
  }, [deleted, day]);
  const save: Save = async (path, method, body, date) => {
    wait(true);
    warn("");
    try {
      await api(path, method, body);
      open("");
      setDeleted(false);
      reload(date);
    } catch (e) {
      warn((e as Error).message);
    } finally {
      wait(false);
    }
  };
  const toggle = (key: string) => {
    open(key === panel ? "" : key);
    warn("");
  };
  const rows = deleted ? archive : books;
  return (
    <article className="shelf">
      <fieldset disabled={busy}>
        <footer>
          <h2>
            <BookOpen />
            阅读书单
          </h2>
          <button
            className="ghost"
            onClick={() => {
              open("");
              warn("");
              setDeleted(!deleted);
              setArchive([]);
            }}
          >
            <Archive />
            {deleted ? "返回书单" : "已删除"}
          </button>
        </footer>
        <footer>
          <small>
            {day} · {rows.length} 本
          </small>
          {!deleted && (
            <button onClick={() => toggle("new")}>
              <Plus />
              {panel === "new" ? "取消添加" : "添加书"}
            </button>
          )}
        </footer>
        {error && <aside role="alert">{error}</aside>}
        {panel === "new" && <EditBook save={save} />}
        {!rows.length && !panel && (
          <p>
            <small>
              {deleted
                ? "没有已删除的书"
                : "还没有书，添加一本开始记录阅读进度。"}
            </small>
          </p>
        )}
        {rows.map((b, i) => (
          <section className="row" key={b.id}>
            <div className="book-title">
              <span className={"spine tone" + (i % 3)}>
                <BookOpen />
              </span>
              <div>
                <h3>{b.title}</h3>
                <small>
                  {state(b)} · {b.current_page} / {b.total_pages} 页
                </small>
              </div>
              <strong>{b.progress_percent}%</strong>
            </div>
            <progress
              aria-label={b.title}
              max="100"
              value={b.progress_percent}
            />
            <small>
              所选日 · {b.session_day ? duration(b.minutes) : "未记录"}
            </small>
            <div className="book-actions">
              {deleted ? (
                <button
                  onClick={() => save("books/" + b.id + "/restore", "POST")}
                >
                  <RotateCcw />
                  恢复
                </button>
              ) : (
                <>
                  <button onClick={() => toggle("progress" + b.id)}>
                    {panel === "progress" + b.id ? "取消" : "记进度"}
                  </button>
                  <button
                    className="ghost"
                    onClick={() => toggle("edit" + b.id)}
                  >
                    {panel === "edit" + b.id ? "取消编辑" : "编辑书籍"}
                  </button>
                </>
              )}
              <button className="ghost" onClick={() => toggle("detail" + b.id)}>
                详情
                <ChevronDown />
              </button>
              {!deleted && (
                <button
                  className="ghost"
                  onClick={() =>
                    confirm("从书单移除？每日记录与历史会保留。") &&
                    save("books/" + b.id, "DELETE")
                  }
                >
                  移除
                </button>
              )}
            </div>
            {panel === "progress" + b.id && (
              <Progress book={b} day={day} save={save} />
            )}
            {panel === "edit" + b.id && <EditBook book={b} save={save} />}
            {panel === "detail" + b.id && <Details book={b} />}
          </section>
        ))}
      </fieldset>
    </article>
  );
}
