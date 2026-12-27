import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdir, readdir, writeFile } from "node:fs/promises";
import { basename, join } from "node:path";
import { promisify } from "node:util";
import { getAgentDir, type ExtensionAPI, type ExtensionContext, type Theme } from "@earendil-works/pi-coding-agent";
import { truncateToWidth, visibleWidth } from "@earendil-works/pi-tui";

const WIDGET = "flow-statusline";
const PERMISSION_STATUS = "one-code:permission-status";
const USAGE_RECORDED = "one-code:usage-recorded";
const OUT_OF_BAND_USAGE = "one-code:usage";
const GIT_TIMEOUT_MS = 2_000;
const DAILY_REFRESH_MS = 30_000;
const COST_RECORD = /^([a-f0-9]{64})\.([\d.e+-]+)\.cost$/;
const runFile = promisify(execFile);

type GitInfo = {
  branch: string; dirty: boolean; repo?: string; worktree: boolean;
  ahead?: number; behind?: number; added?: number; removed?: number;
};
type View = {
  model: string; cwd: string; window?: number; percent?: number; effort: string;
  permission?: string; git?: GitInfo; cost?: number; daily?: number;
};
type Usage = { cost?: { total?: number } };
type Entry = {
  id?: string; timestamp?: string; type?: string; customType?: string;
  usage?: Usage; message?: { usage?: Usage }; data?: { cost?: number };
};

const safeText = (value: string): string => value.replace(/[\x00-\x1f\x7f-\x9f]/g, " ");
const money = (value: number | undefined): string => value === undefined ? "n/a" : `$${value.toFixed(2)}`;

export function localDay(date: Date): string {
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()].map(value => String(value).padStart(2, "0")).join("-");
}

export function usageTotals(entries: readonly Entry[], day: string): { session?: number; records: Map<string, number> } {
  let session: number | undefined;
  const records = new Map<string, number>();
  for (const entry of entries) {
    const cost = entry.type === "custom"
      ? entry.customType === OUT_OF_BAND_USAGE ? entry.data?.cost : undefined
      : entry.type === "message" ? entry.message?.usage?.cost?.total : entry.usage?.cost?.total;
    if (typeof cost !== "number" || !Number.isFinite(cost) || cost < 0) continue;
    session = (session ?? 0) + cost;
    if (!entry.id || !entry.timestamp || localDay(new Date(entry.timestamp)) !== day) continue;
    // Pi preserves both fields when it copies entries into a fork.
    const key = createHash("sha256").update(JSON.stringify([entry.timestamp, entry.id])).digest("hex");
    records.set(key, cost);
  }
  return { session, records };
}

export function parseGitInfo(status: string, paths: string, diff?: string): GitInfo | undefined {
  const rows = status.trimEnd().split("\n");
  const field = (name: string) => {
    const prefix = `# branch.${name} `;
    return rows.find(row => row.startsWith(prefix))?.slice(prefix.length);
  };
  const head = field("head");
  if (!head) return undefined;
  const counts = field("ab")?.match(/^\+(\d+) -(\d+)$/);
  const [gitDir, commonDir, root] = paths.trimEnd().split("\n");
  const result: GitInfo = {
    branch: head === "(detached)" ? field("oid")?.slice(0, 8) ?? "detached" : head,
    dirty: rows.some(row => row.length > 0 && !row.startsWith("#")),
    repo: root ? basename(root) : undefined,
    worktree: Boolean(gitDir && commonDir && gitDir !== commonDir),
    ahead: counts ? Number(counts[1]) : undefined,
    behind: counts ? Number(counts[2]) : undefined,
  };
  if (diff !== undefined) {
    result.added = 0;
    result.removed = 0;
    for (const row of diff.split("\n")) {
      const counts = row.match(/^(\d+)\t(\d+)\t/);
      if (!counts) continue;
      result.added += Number(counts[1]);
      result.removed += Number(counts[2]);
    }
  }
  return result;
}

export function renderStatus(view: View, theme: Pick<Theme, "fg">, width: number): string[] {
  if (width <= 0) return [];
  const paint = (color: Parameters<Theme["fg"]>[0], text: string) => theme.fg(color, safeText(text));
  const row = (left: string, right = "", preserveRight = false) => {
    const gap = width - visibleWidth(left) - visibleWidth(right);
    if (right && gap >= 2) return left + " ".repeat(gap) + right;
    if (right && preserveRight) {
      const remaining = width - visibleWidth(right) - 2;
      return remaining > 0 ? `${truncateToWidth(left, remaining)}  ${right}` : truncateToWidth(right, width);
    }
    return truncateToWidth(right ? `${left}  ${right}` : left, width);
  };
  const dir = basename(view.cwd) || view.cwd;
  const git = view.git;
  const identity = [paint("warning", `Model: ${view.model}`), paint("accent", dir)];
  if (git) {
    identity.push(paint(git.dirty ? "error" : "success", `⌂${git.branch}`));
    if (git.added || git.removed) identity.push(`Δ tracked ${paint("success", `+${git.added ?? 0}`)}/${paint("error", `-${git.removed ?? 0}`)}`);
  }
  const repo = [git?.worktree ? paint("success", "🌿worktree") : "", git?.repo && git.repo !== dir ? paint("accent", git.repo) : "",
    git?.ahead ? paint("success", `↑${git.ahead}`) : "", git?.behind ? paint("error", `↓${git.behind}`) : ""].filter(Boolean).join("  ");
  const percent = typeof view.percent === "number" && Number.isFinite(view.percent) ? Math.max(0, Math.min(100, view.percent)) : undefined;
  const filled = percent === undefined ? 0 : Math.floor(percent / 10);
  const bar = percent === undefined ? "Ctx usage: n/a" : `Ctx ${paint(percent >= 90 ? "error" : percent >= 70 ? "warning" : "success", "█".repeat(filled) + "░".repeat(10 - filled))} ${percent.toFixed(1)}%`;
  const permission = view.permission ? paint(view.permission === "bypassPermissions" ? "error" : "muted", `[${view.permission}]`) : "";
  return [
    row(identity.join("  ")),
    row(paint("warning", `Ctx window: ${view.window ? `${(view.window / 1000).toFixed(1)}k` : "n/a"}`), repo),
    row(`Usage est.: ${money(view.cost)}  ${paint("dim", `Daily: ${money(view.daily)}`)}`, permission, true),
    row(bar, paint("accent", `effort:${view.effort}  🧠${view.effort === "off" ? "off" : "on"}`)),
  ];
}

async function readGit(cwd: string): Promise<GitInfo | undefined> {
  const git = async (args: string[]): Promise<string | undefined> => {
    try {
      const { stdout } = await runFile("git", ["--no-optional-locks", "-c", "core.fsmonitor=false", ...args], {
        cwd, timeout: GIT_TIMEOUT_MS, maxBuffer: 1_048_576, encoding: "utf8",
      });
      return stdout;
    } catch {
      return undefined;
    }
  };
  const [status, paths, diff] = await Promise.all([
    git(["status", "--porcelain=v2", "--branch", "--ahead-behind"]),
    git(["rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel"]),
    git(["diff", "--no-ext-diff", "--no-textconv", "--numstat", "HEAD", "--"]),
  ]);
  return status === undefined || paths === undefined ? undefined : parseGitInfo(status, paths, diff);
}

async function dailyUsage(dir: string, records: ReadonlyMap<string, number>, saved: Set<string>): Promise<number | undefined> {
  if (records.size > 0) await mkdir(dir, { recursive: true, mode: 0o700 });
  for (const [key, cost] of records) {
    if (saved.has(key)) continue;
    // The complete record is the filename; opening it exclusively is atomic.
    // Another process or a fork recording the same usage cannot overwrite it.
    try {
      await writeFile(join(dir, `${key}.${cost}.cost`), "", { flag: "wx", mode: 0o600 });
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
    }
    saved.add(key);
  }
  const entries = await readdir(dir, { withFileTypes: true });
  const counted = new Set<string>();
  let sum: number | undefined;
  for (const entry of entries) {
    if (!entry.isFile()) continue;
    const match = COST_RECORD.exec(entry.name);
    if (!match || counted.has(match[1])) continue;
    const cost = Number(match[2]);
    if (!Number.isFinite(cost) || cost < 0) continue;
    counted.add(match[1]);
    sum = (sum ?? 0) + cost;
  }
  return sum;
}

export default function flowStatusline(pi: ExtensionAPI): void {
  let ctx: ExtensionContext | undefined;
  let repaint = () => {};
  let permission: string | undefined;
  let git: GitInfo | undefined;
  let sessionCost: number | undefined;
  let dailyCost: number | undefined;
  let gitRevision = 0;
  let costRevision = 0;
  let usageRefresh: ReturnType<typeof setInterval> | undefined;
  let updatingDaily = false;
  let ledgerDay: string | undefined;
  let savedRecords = new Set<string>();

  const refreshGit = (current: ExtensionContext) => {
    const revision = ++gitRevision;
    void readGit(current.cwd).then(value => {
      if (revision !== gitRevision || ctx !== current) return;
      git = value;
      repaint();
    });
  };
  const refreshUsage = (current: ExtensionContext) => {
    const day = localDay(new Date());
    const { session, records } = usageTotals(current.sessionManager.getEntries() as readonly Entry[], day);
    sessionCost = session;
    repaint();
    if (updatingDaily || !current.sessionManager.getSessionFile()) return;
    if (ledgerDay !== day) {
      ledgerDay = day;
      savedRecords = new Set<string>();
      dailyCost = undefined;
    }
    updatingDaily = true;
    const revision = ++costRevision;
    const dir = join(getAgentDir(), "flow-statusline", "usage", day);
    void dailyUsage(dir, records, savedRecords).catch(() => undefined).then(value => {
      if (revision !== costRevision || ctx !== current) return;
      updatingDaily = false;
      dailyCost = value;
      repaint();
    });
  };

  pi.events.on(PERMISSION_STATUS, data => {
    const mode = (data as { mode?: unknown } | undefined)?.mode;
    if (typeof mode !== "string") return;
    permission = mode;
    repaint();
  });
  pi.events.on(USAGE_RECORDED, () => { if (ctx) refreshUsage(ctx); });
  pi.on("session_start", (_event, current) => {
    if (!current.hasUI || current.mode !== "tui") return;
    ctx = current;
    current.ui.setWidget(WIDGET, (tui, theme) => {
      repaint = () => tui.requestRender();
      return {
        invalidate() {},
        render(width: number) {
          const context = current.getContextUsage();
          return renderStatus({ model: current.model?.name ?? "n/a", cwd: current.cwd,
            window: context?.contextWindow ?? current.model?.contextWindow, percent: context?.percent ?? undefined,
            effort: pi.getThinkingLevel(), permission, git, cost: sessionCost, daily: dailyCost }, theme, width);
        },
      };
    }, { placement: "belowEditor" });
    refreshGit(current);
    refreshUsage(current);
    usageRefresh = setInterval(() => refreshUsage(current), DAILY_REFRESH_MS);
    usageRefresh.unref();
  });
  pi.on("agent_settled", () => { if (ctx) { refreshGit(ctx); refreshUsage(ctx); } });
  pi.on("session_tree", () => { if (ctx) { refreshGit(ctx); refreshUsage(ctx); } });
  pi.on("session_compact", () => { if (ctx) refreshUsage(ctx); });
  pi.on("model_select", () => repaint());
  pi.on("thinking_level_select", () => repaint());
  pi.on("session_shutdown", () => {
    ctx = undefined;
    repaint = () => {};
    permission = undefined;
    git = undefined;
    sessionCost = undefined;
    dailyCost = undefined;
    clearInterval(usageRefresh);
    usageRefresh = undefined;
    updatingDaily = false;
    ledgerDay = undefined;
    savedRecords = new Set<string>();
    gitRevision++;
    costRevision++;
  });
}
