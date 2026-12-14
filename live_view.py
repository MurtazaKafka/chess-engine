"""Live viewer and play page for the chess engine. This file was created by Claude.
   No algorithmic work central to the project is performed, it is solely utilized
   as a visualizer for training, testing, and playing.

1. publish(board, ...)  - call from train.py / run_matches.py after each move.
   Writes live/<channel>.json. Cheap: at most ~5 writes a second per channel,
   unless force=True (use that at game end). Pass pv=<list of moves> to draw
   the engine's expected line as arrows.

2. python live_view.py  - opens a local page at http://localhost:8000 with:
   - a live board per channel (with expected-line arrows when pv is given)
   - a board where you can play against the engine with any saved weights
   - heatmaps of any saved weights

"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import chess

ROOT = os.path.dirname(os.path.abspath(__file__))
LIVE_DIR = os.path.join(ROOT, "live")
WEIGHTS_DIR = os.path.join(ROOT, "weights")
PV_PLIES = 4  # how many moves of an expected line to send to the page

_last_publish = {}
_history = {}  # per channel: the game being recorded (expected lines and evals per ply)


def _san_list(board, moves):
    """(uci, san) for a list of moves played from board. Stops at the first illegal one."""
    out, b = [], board.copy(stack=False)
    for m in moves:
        m = chess.Move.from_uci(m) if isinstance(m, str) else m
        if m not in b.legal_moves:
            break
        out.append((m.uci(), b.san(m)))
        b.push(m)
    return out


def _game_record(channel, board):
    """Track which game a call belongs to; a new game gets a new id."""
    stack = board.move_stack
    first = [m.uci() for m in stack[:4]]
    h = _history.get(channel)
    n = min(len(first), len(h["first"])) if h else 0
    if h is None or h["ended"] or len(stack) < h["plies"] or first[:n] != h["first"][:n]:
        h = {"gid": h["gid"] + 1 if h else 1, "plies": 0, "first": first,
             "pv": {}, "pv_san": {}, "who": {}, "eval": {}, "ended": False}
        _history[channel] = h
    h["plies"] = len(stack)
    if len(first) > len(h["first"]):
        h["first"] = first
    return h


def publish(board, channel="train", force=False, min_interval=0.2, pv=None, **info):
    """Send the current position to the viewer.

    Call after every move. The viewer replays each game at a watchable speed and
    skips games that finished while it was busy showing an earlier one.

    board:   the chess.Board being played
    channel: a name for this process, e.g. "train", "learned_vs_sf"
    force:   use force=True ONCE at the end of each game; it marks the game finished
    pv:      expected line FROM THIS POSITION (list of chess.Move or UCI strings).
             Right after an engine moves, that's result.line[1:].
    info:    anything extra to show, e.g. game=i, record="91-155-18", eval=white_score,
             pv_from="stockfish"
    """
    h = _game_record(channel, board)
    k = len(board.move_stack)
    if pv:
        line = _san_list(board, pv[:PV_PLIES])
        h["pv"][k] = [u for u, _ in line]
        h["pv_san"][k] = [s for _, s in line]
        h["who"][k] = info.get("pv_from", "engine")
    if isinstance(info.get("eval"), (int, float)):
        h["eval"][k] = info["eval"]
    if force:
        h["ended"] = True

    now = time.time()
    if not force and now - _last_publish.get(channel, 0) < min_interval:
        return
    _last_publish[channel] = now

    # every position of the game so far, so the viewer can replay it move by move
    replay = board.root()
    fens, ucis, sans = [replay.fen()], [], []
    for m in board.move_stack:
        ucis.append(m.uci())
        sans.append(replay.san(m))
        replay.push(m)
        fens.append(replay.fen())

    state = {
        "gid": h["gid"],
        "final": force,
        "fens": fens,
        "ucis": ucis,
        "sans": sans,
        "pv": [h["pv"].get(i, []) for i in range(len(fens))],
        "pv_san": [h["pv_san"].get(i, []) for i in range(len(fens))],
        "pv_from": [h["who"].get(i) for i in range(len(fens))],
        "eval": [h["eval"].get(i) for i in range(len(fens))],
        "result": board.result() if board.is_game_over() else ("stopped (move cap)" if force else "*"),
        "time": now,
        "info": {key: v for key, v in info.items() if key not in ("eval", "pv_from")},
    }
    os.makedirs(LIVE_DIR, exist_ok=True)
    names = [f"{channel}.json"] + ([f"{channel}.last.json"] if force else [])
    for name in names:
        path = os.path.join(LIVE_DIR, name)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(state, f, default=str)
        os.replace(tmp, path)  # atomic, so the viewer never reads a half-written file


# ----------------------------------------------------------------- weights

def _list_channels():
    if not os.path.isdir(LIVE_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(LIVE_DIR)
                  if f.endswith(".json") and not f.endswith(".last.json"))


def _list_checkpoints():
    found = []
    for dirpath, _, files in os.walk(WEIGHTS_DIR):
        for name in files:
            if not name.endswith(".json"):
                continue
            full = os.path.join(dirpath, name)
            try:
                with open(full) as f:
                    data = json.load(f)
                if not isinstance(data, dict) or len(data.get("weights", [])) != 192:
                    continue
                found.append({"path": os.path.relpath(full, WEIGHTS_DIR),
                              "games": data.get("games"),
                              "mtime": os.path.getmtime(full)})
            except (OSError, ValueError):
                continue
    found.sort(key=lambda c: (os.path.dirname(c["path"]), c["games"] or 0, c["path"]))
    return found


def _read_checkpoint(rel):
    full = os.path.realpath(os.path.join(WEIGHTS_DIR, rel))
    if not full.startswith(os.path.realpath(WEIGHTS_DIR) + os.sep) or not os.path.isfile(full):
        return None
    with open(full) as f:
        return json.load(f)


def _hand_set():
    import tables
    for name in ("HAND_SET", "HANDSET", "CPW", "CPW_WEIGHTS"):
        if hasattr(tables, name):
            return list(getattr(tables, name))
    raise ValueError("tables.py has no HAND_SET list")


def _weights_for(choice):
    if choice == "zeros":
        return [0.0] * 192
    if choice == "handset":
        return _hand_set()
    data = _read_checkpoint(choice)
    if data is None:
        raise ValueError(f"no checkpoint {choice}")
    return data["weights"]


# ----------------------------------------------------------------- play mode

def _play(req):
    """Stateless: the page sends the whole move list; we rebuild, apply, reply."""
    board = chess.Board()
    for u in req.get("moves", []):
        board.push(chess.Move.from_uci(u))

    if req.get("move"):
        m = chess.Move.from_uci(req["move"])
        if m not in board.legal_moves:
            return {"error": "illegal move"}
        board.push(m)

    engine_color = chess.BLACK if req.get("user_color", "white") == "white" else chess.WHITE
    out = {"engine_move": None, "pv": [], "pv_san": [], "eval": None, "nodes": None, "secs": None}

    if not board.is_game_over() and board.turn == engine_color:
        from search import search  # imported here so the viewer runs even if search.py breaks
        weights = _weights_for(req.get("weights", "zeros"))
        depth = max(1, min(int(req.get("depth", 2)), 5))
        t = time.time()
        res = search(board, depth, weights)
        out["secs"] = round(time.time() - t, 2)
        out["nodes"] = res.nodes
        out["eval"] = res.score if engine_color == chess.WHITE else -res.score
        out["engine_move"] = board.san(res.move)
        board.push(res.move)
        line = _san_list(board, res.line[1:1 + PV_PLIES])
        out["pv"] = [u for u, _ in line]
        out["pv_san"] = [s for _, s in line]

    out.update({
        "moves": [m.uci() for m in board.move_stack],
        "moves_san": [s for _, s in _san_list(chess.Board(), board.move_stack)],
        "fen": board.fen(),
        "last_move": board.peek().uci() if board.move_stack else None,
        "legal": [m.uci() for m in board.legal_moves],
        "turn": "white" if board.turn else "black",
        "check": board.is_check(),
        "game_over": board.is_game_over(),
        "result": board.result() if board.is_game_over() else None,
    })
    return out


# ----------------------------------------------------------------- server

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, ctype="application/json", code=200):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == "/":
            return self._send(PAGE, "text/html; charset=utf-8")
        if url.path == "/channels":
            return self._send(json.dumps(_list_channels()))
        if url.path == "/state":
            ch = os.path.basename(q.get("ch", [""])[0])
            out = {}
            for key, name in (("current", f"{ch}.json"), ("last", f"{ch}.last.json")):
                try:
                    with open(os.path.join(LIVE_DIR, name)) as f:
                        out[key] = json.load(f)
                except (OSError, ValueError):
                    out[key] = None
            return self._send(json.dumps(out))
        if url.path == "/checkpoints":
            return self._send(json.dumps(_list_checkpoints()))
        if url.path == "/weights":
            data = _read_checkpoint(q.get("path", [""])[0])
            if data is None:
                return self._send("null", code=404)
            return self._send(json.dumps({"games": data.get("games"), "weights": data["weights"]}))
        self._send("not found", "text/plain", 404)

    def do_POST(self):
        if urlparse(self.path).path != "/play":
            return self._send("not found", "text/plain", 404)
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            return self._send(json.dumps(_play(req)))
        except Exception as e:
            return self._send(json.dumps({"error": f"{type(e).__name__}: {e}"}))


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shatranj</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/chessground@9.2.1/assets/chessground.base.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/chessground@9.2.1/assets/chessground.brown.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/chessground@9.2.1/assets/chessground.cburnett.css">
<style id="boardtheme"></style>
<style>
  :root {
    --surface-0: #f6f6f6; --surface-1: #ffffff; --border: #e2e2e2;
    --text-primary: #191919; --text-secondary: #666666;
    --sq-light: #ebe6dc; --sq-dark: #b5a48a; --sq-hi: rgba(242, 166, 0, 0.45);
    --div-neg: #1b64be; --div-mid: #efefef; --div-pos: #ec4647;
    --arrow-reply: #f47230; --arrow-own: #257de0; --accent: #257de0;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --surface-0: #111111; --surface-1: #191919; --border: #2e2e2e;
      --text-primary: #efefef; --text-secondary: #9c9c9c;
      --sq-light: #8a8174; --sq-dark: #5c5246;
      --div-neg: #338ced; --div-mid: #383838; --div-pos: #eb6263;
      --arrow-reply: #e76624; --arrow-own: #338ced; --accent: #338ced;
    }
  }
  * { box-sizing: border-box; }
  body { margin: 0; font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
         background: var(--surface-0); color: var(--text-primary); }
  header { padding: 16px 24px 4px; display: flex; align-items: baseline; gap: 12px; }
  header h1 { margin: 0; font-size: 18px; font-weight: 600; }
  .muted { color: var(--text-secondary); }
  main { padding: 12px 24px 32px; display: grid; gap: 24px; }
  .row { display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; }
  .card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 14px; }
  .card h2 { margin: 0 0 8px; font-size: 14px; font-weight: 600; }
  .empty { color: var(--text-secondary); padding: 8px 0; }
  select, button { font: inherit; color: var(--text-primary); background: var(--surface-1);
                   border: 1px solid var(--border); border-radius: 6px; padding: 4px 8px; }
  button { cursor: pointer; } button:hover { border-color: var(--text-secondary); }
  label { display: inline-flex; gap: 6px; align-items: center; color: var(--text-secondary); }
  .controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }

  .game { width: 340px; }
  .game .top { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; }
  .stale { color: var(--text-secondary); font-size: 12px; white-space: nowrap; overflow: hidden;
           text-overflow: ellipsis; max-width: 210px; }
  .game .top h2 { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .boardwrap { display: flex; gap: 6px; }
  .evalbar { width: 10px; border-radius: 3px; background: #222; position: relative; overflow: hidden; flex: none; }
  .evalbar .w { position: absolute; left: 0; right: 0; bottom: 0; background: #f2f2f2; transition: height .2s; }
  .board { width: 300px; height: 300px; flex: none; border-radius: 4px; overflow: hidden; }
  .board.big { width: 440px; height: 440px; }
  .cg-wrap coords coord { font-weight: 600; }
  .meta { margin-top: 8px; display: grid; grid-template-columns: auto 1fr; gap: 2px 10px; font-size: 13px; }
  .meta dd { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-variant-numeric: tabular-nums; }
  .meta dt { color: var(--text-secondary); } .meta dd { margin: 0; }
  .moves { margin-top: 6px; font: 12px/1.5 ui-monospace, Menlo, monospace; color: var(--text-secondary);
           height: 54px; overflow-y: auto; }
  .pvline { margin-top: 6px; font-size: 12px; }
  .pvtext { height: 18px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .key { display: inline-flex; align-items: center; gap: 4px; margin-right: 10px; color: var(--text-secondary); }
  .key i { display: inline-block; width: 14px; height: 3px; border-radius: 2px; }

  .play { display: flex; flex-wrap: wrap; gap: 20px; }
  .side { width: 300px; }
  .status { font-weight: 600; margin-bottom: 6px; min-height: 20px; }
  .err { color: #ec4647; }

  .heat { width: 176px; }
  .heat h3 { margin: 0 0 4px; font-size: 13px; font-weight: 600; display: flex; justify-content: space-between; }
  .grid { display: grid; grid-template-columns: repeat(8, 20px); grid-auto-rows: 20px; gap: 2px; }
  .cell { border-radius: 3px; font-size: 9px; display: flex; align-items: center; justify-content: center; }
  .cell:hover { outline: 2px solid var(--text-primary); outline-offset: -1px; }
  .legend { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--text-secondary); }
  .legend .ramp { width: 160px; height: 10px; border-radius: 3px;
    background: linear-gradient(90deg, var(--div-neg), var(--div-mid), var(--div-pos)); }
  #tip { position: fixed; pointer-events: none; background: var(--surface-1); color: var(--text-primary);
         border: 1px solid var(--border); border-radius: 6px; padding: 4px 8px; font-size: 12px;
         box-shadow: 0 2px 8px rgba(0,0,0,.2); display: none; z-index: 10; }
</style>
</head>
<body>
<header><h1>Shatranj</h1><span class="muted">live games, play the engine, learned weights</span>
  <label style="margin-left:auto">board <select id="theme">
    <option value="green">green</option><option value="brown">brown</option><option value="blue">blue</option>
  </select></label></header>
<main>
  <section>
    <div class="row" id="games"><div class="empty">Waiting for games... (call publish() from train.py or run_matches.py)</div></div>
  </section>

  <section class="card">
    <h2>Play the engine</h2>
    <div class="controls">
      <label>weights <select id="pw"></select></label>
      <label>depth <select id="pd"><option>1</option><option selected>2</option><option>3</option><option>4</option></select></label>
      <label>you play <select id="pc"><option value="white">White</option><option value="black">Black</option></select></label>
      <button id="pnew">New game</button>
      <button id="pundo">Take back</button>
      <button id="pflip">Flip board</button>
      <label><input type="checkbox" id="parrows" checked> show engine's plan</label>
    </div>
    <div class="play">
      <div class="boardwrap" id="pwrap"></div>
      <div class="side">
        <div class="status" id="pstatus"></div>
        <dl class="meta" id="pmeta"></dl>
        <div class="pvline pvtext" id="ppv"></div>
        <div class="pvline" id="pkey"><span class="key"><i style="background:var(--arrow-reply)"></i>your expected reply</span>
          <span class="key"><i style="background:var(--arrow-own)"></i>engine's follow-up</span></div>
        <div class="moves" id="pmoves" style="height:160px"></div>
        <div class="muted" style="font-size:12px;margin-top:8px">Drag a piece, or click it and then a square.
          Right-click and drag to draw your own arrows. Pawns promote to a queen.</div>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>Learned weights</h2>
    <div class="controls">
      <select id="ckpt"></select>
      <label><input type="checkbox" id="follow" checked> follow newest file</label>
      <label><input type="checkbox" id="nums"> show values</label>
      <div class="legend"><span>bad for the piece</span><div class="ramp"></div><span>good</span>
        <span id="scale"></span></div>
    </div>
    <div class="muted" style="margin-bottom:10px;font-size:12px">
      Each grid is one piece's bonus (in pawns) on each square, from White's side with rank 1 at the bottom.
      Left and right halves mirror each other because the files are folded. "avg" is the piece's average
      bonus, which acts as a change to that piece's value.</div>
    <div class="row" id="heats"><div class="empty">No checkpoints found in weights/</div></div>
  </section>
</main>
<div id="tip"></div>
<script type="module">
import { Chessground } from "https://cdn.jsdelivr.net/npm/chessground@9.2.1/dist/chessground.min.js";
const PIECES = ["Pawn","Knight","Bishop","Rook","Queen","King"];
const FILES = "abcdefgh";
const tip = document.getElementById("tip");

function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text; return e; }
function showTip(e, text) { tip.textContent = text; tip.style.display = "block";
  tip.style.left = (e.clientX + 12) + "px"; tip.style.top = (e.clientY + 12) + "px"; }
function hideTip() { tip.style.display = "none"; }
function cssVar(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

function fmtEval(v) { if (v == null) return "\u2014"; if (Math.abs(v) < 0.005) v = 0;
  return (v > 0 ? "+" : "") + v.toFixed(2); }
function numberedMoves(mv) {
  let t = ""; for (let i = 0; i < mv.length; i++) t += (i % 2 === 0 ? (i / 2 + 1) + ". " : "") + mv[i] + " ";
  return t;
}

// ---------- board themes (square colors only; pieces are the open-source cburnett set)
const THEMES = { green: ["#ffffdd", "#86a666"], brown: ["#f0d9b5", "#b58863"], blue: ["#dee3e6", "#8ca2ad"] };
function applyTheme(name) {
  const [light, dark] = THEMES[name] || THEMES.green;
  let rects = "";
  for (let r = 0; r < 8; r++) for (let f = 0; f < 8; f++)
    if ((r + f) % 2) rects += `<rect x="${f}" y="${r}" width="1" height="1" fill="${dark}"/>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8" shape-rendering="crispEdges">${rects}</svg>`;
  document.getElementById("boardtheme").textContent =
    `cg-board { background-color: ${light}; background-image: url("data:image/svg+xml;base64,${btoa(svg)}"); }
     .cg-wrap coords coord { color: rgba(0, 0, 0, .55) !important; text-shadow: none; }`;
  try { localStorage.setItem("boardTheme", name); } catch (e) {}
}
const themeSel = document.getElementById("theme");
try { themeSel.value = localStorage.getItem("boardTheme") || "green"; } catch (e) {}
applyTheme(themeSel.value);
themeSel.addEventListener("change", () => applyTheme(themeSel.value));

// ---------- a reusable board (chessground) with expected-line arrows
const BRUSHES = {};
for (const [kind, v] of [["reply", "--arrow-reply"], ["own", "--arrow-own"]])
  [0.9, 0.72, 0.55, 0.4].forEach((op, i) =>
    BRUSHES[kind + i] = { key: kind + i, color: cssVar(v), opacity: op, lineWidth: 12 });

function makeBoard(big, onMove) {
  const holder = el("div", "board" + (big ? " big" : ""));
  const api = { el: holder, flipped: false };
  api.cg = Chessground(holder, {
    viewOnly: !onMove, coordinates: !!big,
    animation: { enabled: true, duration: 180 },
    highlight: { lastMove: true, check: true },
    movable: { free: false, color: undefined, showDests: true,
               events: { after: (orig, dest) => onMove && onMove(orig, dest) } },
    premovable: { enabled: false },
    drawable: { enabled: !!onMove, visible: true, brushes: BRUSHES },
  });
  // chessground caches the board's screen position; this page's layout shifts as live boards
  // appear, so refresh that cache right before every click or drag
  for (const ev of ["mousedown", "touchstart"])
    holder.addEventListener(ev, () => api.cg.state.dom.bounds.clear(), { capture: true, passive: true });
  api.build = () => api.cg.set({ orientation: api.flipped ? "black" : "white" });
  api.render = (fen, opts = {}) => {
    const shapes = (opts.arrows || []).map((a, i) =>
      ({ orig: a.uci.slice(0, 2), dest: a.uci.slice(2, 4), brush: a.kind + Math.min(i, 3) }));
    const cfg = {
      orientation: api.flipped ? "black" : "white",
      lastMove: opts.last ? [opts.last.slice(0, 2), opts.last.slice(2, 4)] : undefined,
      check: !!opts.check,
      movable: { color: opts.movable, dests: opts.dests || new Map() },
      drawable: { autoShapes: shapes },
    };
    if (fen) {  // fen === null keeps the pieces where they are (e.g. right after you drop one)
      cfg.fen = fen;
      cfg.turnColor = fen.split(" ")[1] === "w" ? "white" : "black";
    }
    api.cg.set(cfg);
  };
  return api;
}

// arrows for an expected line: the side to move first is the "reply"
function pvArrows(pv, ownSideFirst) {
  return (pv || []).map((u, i) => ({ uci: u, kind: (i % 2 === 0) === ownSideFirst ? "own" : "reply" }));
}

// ---------- live games: each channel replays one game at a time at a watchable speed,
// then jumps to whatever game is current (games in between are skipped)
const cards = {}, latest = {};
const SPEEDS = [["0.25", "fast"], ["0.6", "normal"], ["1.2", "slow"], ["live", "live (no replay)"]];
function gameCard(ch) {
  if (cards[ch]) return cards[ch];
  const c = el("div", "card game");
  const top = el("div", "top"); top.append(el("h2", null, ch)); const s = el("span", "stale"); top.append(s);
  const ctl = el("div", "controls"); ctl.style.margin = "0 0 6px";
  const sp = el("select"); SPEEDS.forEach(([v, t]) => { const o = el("option", null, t); o.value = v; sp.append(o); });
  sp.value = "0.6"; const lab = el("label"); lab.append("speed", sp); ctl.append(lab);
  const wrap = el("div", "boardwrap"); const bar = el("div", "evalbar"); const w = el("div", "w"); bar.append(w);
  const board = makeBoard(false, null); wrap.append(bar, board.el);
  const meta = el("dl", "meta");
  const pv = el("div", "pvline pvtext");
  const key = el("div", "pvline");
  const k1 = el("span", "key"); k1.append(el("i"), "expected reply"); k1.firstChild.style.background = "var(--arrow-reply)";
  const k2 = el("span", "key"); k2.append(el("i"), ""); k2.firstChild.style.background = "var(--arrow-own)";
  key.append(k1, k2);
  const moves = el("div", "moves");
  c.append(top, ctl, wrap, meta, pv, key, moves);
  document.getElementById("games").append(c);
  return cards[ch] = { s, sp, w, bar, board, meta, pv, key, k2, moves, keys: [],
                       game: null, idx: 0, next: 0, hold: 0 };
}

function drawFrame(ch, g, game, idx, liveGid) {
  const fen = game.fens[idx], last = idx > 0 ? game.ucis[idx - 1] : null;
  g.board.render(fen, { last, arrows: pvArrows(game.pv[idx], false) });
  const ending = idx === game.fens.length - 1 && game.final;
  const behind = liveGid != null && liveGid !== game.gid;
  const cur = latest[ch] && latest[ch].current;
  const age = cur ? Date.now() / 1000 - cur.time : 0;
  g.s.textContent = cur && !cur.final && age > 10 ? "no update for " + Math.round(age) + "s" :
                    ending ? "game over " + (game.result || "") :
                    behind ? "replaying, live is " + (liveGid - game.gid) + " game(s) ahead" :
                    (fen.split(" ")[1] === "w" ? "white" : "black") + " to move";
  const ev = game.eval[idx];
  g.bar.style.visibility = ev == null ? "hidden" : "visible";
  if (ev != null) g.w.style.height = (50 + 50 * Math.tanh(0.25 * ev)) + "%";
  // same rows every frame (keys seen so far stay, missing values show a dash) so nothing jumps
  for (const k of Object.keys(game.info || {})) if (!g.keys.includes(k)) g.keys.push(k);
  g.meta.replaceChildren();
  const rows = [["ply", idx + " / " + (game.fens.length - 1) + (game.final ? "" : "+")],
                ["eval (White)", fmtEval(ev)]];
  for (const k of g.keys) rows.push([k, (game.info || {})[k] ?? "\u2014"]);
  for (const [k, v] of rows) g.meta.append(el("dt", null, k), el("dd", null, String(v)));
  const pvs = game.pv_san[idx], who = game.pv_from[idx] || "engine";
  g.pv.replaceChildren();
  if (pvs && pvs.length) g.pv.append(el("span", "muted", who + " expects: "), el("span", null, pvs.join(" ")));
  else g.pv.append(el("span", "muted", "no expected line for this move"));
  if (pvs && pvs.length) g.k2.lastChild.textContent = who + "'s follow-up";
  g.moves.textContent = numberedMoves(game.sans.slice(0, idx));
  g.moves.scrollTop = g.moves.scrollHeight;
}

function stepChannel(ch, now) {
  const g = cards[ch], d = latest[ch];
  if (!g || !d || now < g.next) return;
  const cur = d.current, done = d.last;
  const speed = g.sp.value;
  if (speed === "live") {             // just show the newest position
    if (cur) drawFrame(ch, g, cur, cur.fens.length - 1, null);
    g.game = null; g.next = now + 300; return;
  }
  g.next = now + parseFloat(speed) * 1000;
  if (!g.game) {                      // pick the game that is happening now
    const pick = cur && !cur.final ? cur : (cur || done);
    if (!pick) return;
    g.game = pick; g.idx = 0; g.hold = 0;
  }
  // refresh our copy of the game we're showing (it may have new moves or have finished)
  if (cur && cur.gid === g.game.gid) g.game = cur;
  else if (done && done.gid === g.game.gid) g.game = done;
  const n = g.game.fens.length - 1;
  if (g.idx < n) g.idx++;
  else if (g.game.final || (cur && cur.gid !== g.game.gid && !(done && done.gid === g.game.gid))) {
    // finished (or its record is gone): hold the final position a moment, then move on
    if (!g.hold) g.hold = now + 2000;
    else if (now > g.hold) { g.game = null; g.next = now; return; }
  }
  drawFrame(ch, g, g.game, g.idx, cur ? cur.gid : null);
}

async function pollGames() {
  try {
    const chans = await (await fetch("/channels")).json();
    if (chans.length) { const e = document.querySelector("#games .empty"); if (e) e.remove(); }
    for (const ch of chans) {
      const d = await (await fetch("/state?ch=" + encodeURIComponent(ch))).json();
      if (d && (d.current || d.last)) { latest[ch] = d; gameCard(ch); }
    }
  } catch (e) {}
  setTimeout(pollGames, 300);
}
setInterval(() => { const now = Date.now(); for (const ch of Object.keys(cards)) stepChannel(ch, now); }, 50);

// ---------- play the engine
const P = { moves: [], fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", legal: [],
            last: null, pv: [], selected: null, busy: false, over: false, info: null };
const pboard = makeBoard(true, onUserMove);
document.getElementById("pwrap").append(pboard.el);
window.shatranjPlayBoard = pboard;  // handy for debugging in the browser console
const userColor = () => document.getElementById("pc").value;

function myTurn() { return !P.busy && !P.over && P.fen.split(" ")[1] === userColor()[0]; }
function renderPlay() {
  const showPlan = document.getElementById("parrows").checked;
  const dests = new Map();
  if (myTurn()) for (const u of P.legal) {
    const k = u.slice(0, 2); if (!dests.has(k)) dests.set(k, []);
    if (!dests.get(k).includes(u.slice(2, 4))) dests.get(k).push(u.slice(2, 4));
  }
  if (P.busy && P.pending)   // your move is already on the board; don't reset it while the engine thinks
    pboard.render(null, { last: P.pending, movable: undefined, arrows: [] });
  else
    pboard.render(P.fen, { last: P.last, check: P.check, dests,
                           movable: myTurn() ? userColor() : undefined,
                           arrows: showPlan ? pvArrows(P.pv, false) : [] });
  document.getElementById("pkey").style.visibility = showPlan ? "visible" : "hidden";
  const st = document.getElementById("pstatus");
  st.classList.remove("err");
  if (P.error) { st.textContent = P.error; st.classList.add("err"); }
  else st.textContent = P.over ? "Game over: " + P.result : P.busy ? "Engine is thinking..." :
                        myTurn() ? "Your move" : "";
  const meta = document.getElementById("pmeta"); meta.replaceChildren();
  const info = P.info || {};
  for (const k of ["engine played", "eval (White)", "positions searched", "time"]) {
    const v = info[k]; meta.append(el("dt", null, k), el("dd", null, v == null ? "\u2014" : String(v)));
  }
  const ppv = document.getElementById("ppv"); ppv.replaceChildren();
  if (showPlan && P.pvSan && P.pvSan.length) ppv.append(el("span", "muted", "engine expects: "), el("span", null, P.pvSan.join(" ")));
  const mv = document.getElementById("pmoves"); mv.textContent = numberedMoves(P.san || []);
  mv.scrollTop = mv.scrollHeight;
}
async function sendPlay(move) {
  P.busy = true; P.error = null; renderPlay();
  try {
    const res = await (await fetch("/play", { method: "POST", body: JSON.stringify({
      moves: P.moves, move, user_color: userColor(),
      weights: document.getElementById("pw").value, depth: +document.getElementById("pd").value }) })).json();
    if (res.error) { P.error = res.error; }
    else {
      Object.assign(P, { moves: res.moves, fen: res.fen, legal: res.legal, last: res.last_move,
        pv: res.pv, pvSan: res.pv_san, san: res.moves_san, over: res.game_over, result: res.result,
        check: res.check });
      if (res.engine_move) P.info = { "engine played": res.engine_move,
        "eval (White)": res.eval === null ? null : fmtEval(res.eval),
        "positions searched": res.nodes, "time": res.secs + "s" };
    }
  } catch (e) { P.error = "Could not reach the viewer server"; }
  P.busy = false; P.pending = null; renderPlay();
}
function onUserMove(orig, dest) {
  const cands = P.legal.filter(u => u.startsWith(orig) && u.slice(2, 4) === dest);
  if (!cands.length || !myTurn()) return renderPlay();
  const move = cands.find(u => u.length === 4 || u.endsWith("q")) || cands[0];
  P.pv = []; P.pvSan = []; P.pending = move; sendPlay(move);
}
function newGame() {
  Object.assign(P, { moves: [], legal: [], last: null, pv: [], pvSan: [], san: [], selected: null,
                     over: false, info: null, error: null,
                     fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1" });
  pboard.flipped = userColor() === "black";
  sendPlay(null);  // gets legal moves, or the engine's first move if you play Black
}
document.getElementById("pnew").addEventListener("click", newGame);
document.getElementById("parrows").addEventListener("change", renderPlay);
document.getElementById("pc").addEventListener("change", newGame);
document.getElementById("pflip").addEventListener("click", () => { pboard.flipped = !pboard.flipped; renderPlay(); });
document.getElementById("pundo").addEventListener("click", () => {
  if (P.busy) return;
  // remove the engine's reply and your last move; if that leaves the engine to move
  // (e.g. you play Black and undo everything), the server just plays its move again
  const back = P.fen.split(" ")[1] === userColor()[0] ? 2 : 1;
  P.moves = P.moves.slice(0, Math.max(0, P.moves.length - back));
  P.pv = []; P.pvSan = []; P.info = null; P.over = false;
  sendPlay(null);
});

// ---------- weights heatmaps
let ckpts = [];
function cellColor(v, max) {
  const t = Math.min(1, Math.abs(v) / max);
  return `color-mix(in oklab, ${v >= 0 ? "var(--div-pos)" : "var(--div-neg)"} ${Math.round(t * 100)}%, var(--div-mid))`;
}
function renderWeights(data) {
  const holder = document.getElementById("heats"); holder.replaceChildren();
  const w = data.weights, max = Math.max(0.05, ...w.map(Math.abs));
  document.getElementById("scale").textContent = "scale ±" + max.toFixed(2) + " pawns";
  const showNums = document.getElementById("nums").checked;
  for (let p = 0; p < 6; p++) {
    const box = el("div", "heat"), slice = w.slice(p * 32, p * 32 + 32);
    const mean = slice.reduce((a, b) => a + b, 0) / 32;
    const h = el("h3"); h.append(el("span", null, PIECES[p]),
      el("span", "muted", "avg " + (mean >= 0 ? "+" : "") + mean.toFixed(2)));
    const grid = el("div", "grid");
    for (let r = 7; r >= 0; r--) for (let f = 0; f < 8; f++) {
      const v = w[p * 32 + 4 * r + Math.min(f, 7 - f)];
      const c = el("div", "cell", showNums ? Math.round(v * 100) : "");
      c.style.background = cellColor(v, max);
      c.addEventListener("mousemove", e => showTip(e,
        `${PIECES[p]} on ${FILES[f] + (r + 1)}/${FILES[7 - f] + (r + 1)}: ${(v >= 0 ? "+" : "") + v.toFixed(3)} pawns`));
      c.addEventListener("mouseleave", hideTip);
      grid.append(c);
    }
    box.append(h, grid); holder.append(box);
  }
}
async function loadSelected() {
  const sel = document.getElementById("ckpt"); if (!sel.value) return;
  const data = await (await fetch("/weights?path=" + encodeURIComponent(sel.value))).json();
  if (data) renderWeights(data);
}
function fillPlayWeights(list) {
  const sel = document.getElementById("pw"), keep = sel.value;
  const opts = [["zeros", "material only (zeros)"], ["handset", "hand-set (tables.py)"]]
    .concat(list.map(c => [c.path, c.path]));
  sel.replaceChildren(...opts.map(([v, t]) => { const o = el("option", null, t); o.value = v; return o; }));
  if (keep && opts.some(([v]) => v === keep)) sel.value = keep;
  else if (list.length) sel.value = list[list.length - 1].path;
}
async function pollCheckpoints() {
  try {
    const list = await (await fetch("/checkpoints")).json();
    const sel = document.getElementById("ckpt");
    const changed = JSON.stringify(list.map(c => c.path)) !== JSON.stringify(ckpts.map(c => c.path));
    ckpts = list;
    if (changed) {
      fillPlayWeights(list);
      const keep = sel.value;
      sel.replaceChildren(...list.map(c => { const o = el("option", null,
        c.path + (c.games != null ? "  (" + c.games + " games)" : "")); o.value = c.path; return o; }));
      if (keep && list.some(c => c.path === keep)) sel.value = keep;
    }
    if (document.getElementById("follow").checked && list.length) {
      const newest = list.reduce((a, b) => (b.mtime > a.mtime ? b : a));
      if (sel.value !== newest.path || changed) { sel.value = newest.path; await loadSelected(); }
    } else if (changed && sel.value) await loadSelected();
  } catch (e) {}
  setTimeout(pollCheckpoints, 5000);
}
document.getElementById("ckpt").addEventListener("change", () => {
  document.getElementById("follow").checked = false; loadSelected(); });
document.getElementById("nums").addEventListener("change", loadSelected);

pollGames();
pollCheckpoints().then(newGame);
</script>
</body>
</html>
"""


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Viewer at http://localhost:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()