"""開啟遊戲並走到任務畫面（每次開始解任務都先做：ulbot start、視窗的開始按鈕、排程）。

流程（2026-12-12 實機確認）：
    Steam 啟動遊戲 → 標題畫面（場景 Unlight，「Click to Start」）按一下 → PreBoot / Boot → 大廳（Lobby）。
    大廳一進去可能連續跳出幾個「Information」視窗（成就獎勵、補償）：按它的 OK（材質 lobby_info_btn）直到沒有。
    再按 QUEST（btn_quest）→ 任務畫面（Quest）。
遊戲本來就開著時從目前的畫面接著走。大廳進得去的畫面（牌組 Edit、合成 Compo、商店 Shop、暗房 Lot、道具 Item、圖鑑 Library、
選項 Option、對戰大廳 Match、Raid、好友 Friend）右上角都有同一個返回按鈕（btn_back，中心 736,16；2026-12-14 實機逐一確認
Compo / Friend 以外的八個）：按它回大廳。任務的對戰打到一半或停在結算（MainA 或 Result 在跑、任務畫面記著進行中的任務）就直接接著打。其他畫面（例如正在對人對戰、劇情）不動它，等到逾時就放棄。
只按上面這幾個按鈕，別的視窗不碰。

排程開的遊戲解完要關掉之前（collect_gifts）：任務畫面的返回按鈕（同一個 btn_back）回大廳，大廳一進去會檢查成就獎勵和補償，
有的話一樣跳 Information 視窗（補償道具按了 OK 才真的領到）：逐一按 OK，連續 3 秒沒有新視窗才關遊戲。
"""
from __future__ import annotations

import json
import time

LAUNCH_S = 240          # 從啟動到連得上遊戲，最多等這麼久（Steam 登入、更新都算在內）
NAV_S = 180             # 連上之後走到任務畫面，最多等這麼久
OTHER_S = 20            # 遊戲本來就開著、停在不認得的畫面：等這麼久還是沒變就放棄（不打擾正在玩的人）
BACK = {"Quest": "任務", "Edit": "牌組", "Compo": "合成", "Shop": "商店", "Lot": "暗房", "Item": "道具", "Library": "圖鑑",
        "Option": "選項", "Match": "對戰大廳", "Raid": "Raid", "Friend": "好友"}     # 有返回按鈕、可以直接退回大廳的畫面
BLOCKED_S = 30          # 大廳有不認得的視窗擋著：等這麼久就放棄
LOBBY_S = 90            # 解完任務回大廳收獎勵：最多花這麼久
HIDDEN = ('Session', 'Loader', 'MainAAssets', 'Bug')      # 一直在背景的場景：說明停在哪裡時不列
QUIET = 6               # 大廳連續這麼多次（每次 0.5 秒）都沒有視窗，才算獎勵都收完了（視窗是一個接一個跳出來的）

_NAV_JS = r"""(() => {
  if (typeof game === 'undefined' || !game.scene) return 'null';
  const act = game.scene.getScenes(true).map(s => s.scene.key);
  const out = {active: act, title: null, ok: [], quest: null, ready: false, blockers: 0, back: null, duel: null};
  const q = game.scene.getScene('Quest');           // 任務的對戰或結算中（任務畫面不在前景，對戰場景 MainA 或結算 Result 在跑）
  if (q && q.quest && q.quest.current_quest_id != null && !act.includes('Quest') && (act.includes('MainA') || act.includes('Result'))) out.duel = q.quest.current_quest_id;
  const vis = o => !!(o && o.scene && o.visible && o.active);
  const u = game.scene.getScene('Unlight');
  if (act.includes('Unlight') && u && vis(u.title) && u.input.enabled && u.cameras.main.alpha === 1)
    out.title = {x: Math.round(u.title.x), y: Math.round(u.title.y)};
  for (const k of BACK_KEYS) {
    const s = act.includes(k) && game.scene.getScene(k), b = s && s.btn_back;
    if (b && vis(b) && b.input && b.input.enabled && s.input.enabled && s.cameras.main.alpha === 1)
      out.back = {scene: k, x: Math.round(b.x + (0.5 - b.originX) * b.displayWidth), y: Math.round(b.y + (0.5 - b.originY) * b.displayHeight)};
  }
  const l = game.scene.getScene('Lobby');
  if (act.includes('Lobby') && l && l.cameras && l.cameras.main) {
    const walk = (o, px, py) => {
      if (!vis(o)) return;
      const x = px + o.x, y = py + o.y;
      if (o.texture && o.texture.key === 'lobby_info_btn' && o.input && o.input.enabled) out.ok.push({x: Math.round(x), y: Math.round(y)});
      if (o.list) o.list.forEach(z => walk(z, x, y));
    };
    l.children.list.forEach(o => walk(o, 0, 0));
    // 蓋在大廳上面、會吃掉點擊的東西（視窗的底板）：有的話先不要按 QUEST
    out.blockers = l.children.list.filter(o => vis(o) && o.depth >= 100 && o.input && o.input.enabled).length;
    out.ready = l.input.enabled && l.cameras.main.alpha === 1;
    const b = l.btn_quest;
    if (vis(b) && b.input && b.input.enabled)
      out.quest = {x: Math.round(b.x + (0.5 - b.originX) * b.displayWidth), y: Math.round(b.y + (0.5 - b.originY) * b.displayHeight)};
  }
  return JSON.stringify(out);
})()""".replace("BACK_KEYS", json.dumps(list(BACK)))


class LaunchError(Exception):
    """開不了遊戲或走不到任務畫面（訊息給使用者看）。retry：重開遊戲再試可能會好
    （要改設定、或使用者自己正在玩的就是 False，不能去關他的遊戲）。"""

    def __init__(self, msg: str, retry: bool = False):
        super().__init__(msg)
        self.retry = retry


class Page:
    """和遊戲的連線：讀狀態（iframe）與點擊（頁面）。遊戲還在載入時連不上，state 回傳 None。"""

    def __init__(self, g=None):
        self.gs, self.g, self.own = None, g, g is None      # g：借用機器人鎖定中的連線（點擊照樣過得去），用完不關

    def state(self) -> dict | None:
        from .ui import cdp
        from .ui import gamestate as G
        try:
            if self.gs is None:
                self.gs = G.GameState()
            v = self.gs._eval(_NAV_JS)
        except (StopIteration, OSError, *cdp.LOST):
            self.gs = None
            return None
        return json.loads(v) if v and v != "null" else None

    def click(self, x: float, y: float) -> None:
        from .ui import cdp
        try:
            if self.g is None:
                self.g = cdp.Game()
            self.g.click(x, y)
        except (StopIteration, OSError, *cdp.LOST):
            self.g = None

    def close(self) -> None:
        for c in (self.g if self.own else None, self.gs):
            try:
                if c is not None:
                    (c.close if hasattr(c, "close") else c.ws.close)()
            except Exception:  # noqa: BLE001
                pass


def goto_quest(page, log, fresh: bool, clock=time, nav_s: float = NAV_S) -> None:
    """從目前的畫面走到任務畫面。fresh：遊戲是這次才開的（任何畫面都等到底）。走不到丟 LaunchError。"""
    t0 = clock.time()
    said, steady, other, blocked, pressed = None, 0, None, None, 0.0
    last: list | None = None                         # 最後看到的場景（逾時的訊息用）
    while clock.time() - t0 < nav_s:
        st = page.state()
        last = st and st["active"]
        now = clock.time()
        if st is None:                               # 還在載入
            clock.sleep(1.0)
            continue
        act = st["active"]
        where = ("quest" if "Quest" in act else "title" if st["title"] else "lobby" if "Lobby" in act else
                 "duel" if st.get("duel") is not None else "other")
        if where != said and where != "other":
            log({"quest": "已在任務畫面", "title": "標題畫面 → Click to Start", "lobby": "大廳",
                 "duel": f"任務 {st.get('duel')} 的對戰進行中：接著打"}[where])
            said = where
        if where in ("quest", "duel"):
            return
        if where == "other" and st.get("back"):      # 牌組 / 商店⋯：按返回回大廳
            b = st["back"]
            if now - pressed > 5:
                log(f"{BACK.get(b['scene'], b['scene'])}畫面 → 返回大廳")
                page.click(b["x"], b["y"])
                pressed, said = now, "back"
            other = None
            clock.sleep(0.5)
            continue
        if where == "other":
            # 剛按完按鈕的轉場、載入也會走到這裡：只有遊戲本來就開著、而且一直停在別的畫面才放棄
            other = other or now
            if not fresh and said is None and now - other > OTHER_S:
                raise LaunchError(f"遊戲停在別的畫面（{'、'.join(a for a in act if a not in HIDDEN) or '?'}），"
                                  "不知道怎麼從這裡回任務畫面：不動它")
            clock.sleep(0.5)
            continue
        other = None
        if where == "title":
            if now - pressed > 5:
                page.click(st["title"]["x"], st["title"]["y"])
                pressed = now
            clock.sleep(0.5)
            continue
        if st["ok"]:                                 # 大廳的 Information 視窗
            log("大廳：Information 視窗 → OK")
            page.click(st["ok"][0]["x"], st["ok"][0]["y"])
            steady, blocked = 0, None
            clock.sleep(0.8)
            continue
        if st["blockers"] or not st["ready"] or not st["quest"]:
            steady = 0
            if st["blockers"]:
                blocked = blocked or now
                if now - blocked > BLOCKED_S:
                    raise LaunchError("大廳有不認得的視窗擋著，沒有去按它：請自己關掉後再試", retry=fresh)
            clock.sleep(0.5)
            continue
        blocked = None
        steady += 1                                  # 連續幾次都沒有視窗才按 QUEST（視窗是一個接一個跳出來的）
        if steady >= 3 and now - pressed > 5:
            log("大廳 → QUEST")
            page.click(st["quest"]["x"], st["quest"]["y"])
            pressed = now
        clock.sleep(0.5)
    at = "、".join(a for a in last if a not in HIDDEN) if last else ""
    raise LaunchError(f"{int(nav_s)} 秒內沒有走到任務畫面（停在 {at or '載入中'}）", retry=True)


def collect_gifts(page, log, clock=time, nav_s: float = LOBBY_S) -> int | None:
    """解完任務、關遊戲前回大廳：進大廳時跳出的成就獎勵、補償道具視窗（Information，按鈕 lobby_info_btn）逐一按 OK 收下。
    回傳按了幾個；走不到大廳或有不認得的視窗擋著回傳 None（不硬按）。"""
    t0 = clock.time()
    n, steady, blocked, pressed, said = 0, 0, None, 0.0, None
    while clock.time() - t0 < nav_s:
        st = page.state()
        now = clock.time()
        if st is None:
            clock.sleep(1.0)
            continue
        if "Lobby" not in st["active"]:
            steady, blocked = 0, None
            if st.get("back") and now - pressed > 5:     # 任務畫面（或其他子畫面）→ 返回大廳
                log(f"回大廳收獎勵：{BACK.get(st['back']['scene'], st['back']['scene'])}畫面 → 返回大廳")
                page.click(st["back"]["x"], st["back"]["y"])
                pressed = now
            clock.sleep(0.5)
            continue
        if said is None:
            log("大廳：看有沒有獎勵視窗")
            said = True
        if st["ok"]:
            n += 1
            log(f"大廳：獎勵 / Information 視窗 → OK（第 {n} 個）")
            page.click(st["ok"][0]["x"], st["ok"][0]["y"])
            steady, blocked = 0, None
            clock.sleep(0.8)
            continue
        if st["blockers"] or not st["ready"]:
            steady = 0
            if st["blockers"]:
                blocked = blocked or now
                if now - blocked > BLOCKED_S:
                    log("!! 大廳有不認得的視窗擋著（例如要自己選卡片的獎勵），沒有去按它")
                    return None
            clock.sleep(0.5)
            continue
        blocked = None
        steady += 1
        if steady >= QUIET:
            log(f"大廳：收下 {n} 個獎勵視窗" if n else "大廳：沒有新的獎勵")
            return n
        clock.sleep(0.5)
    log(f"!! {int(nav_s)} 秒內沒有回到大廳收完獎勵")
    return None


def open_game(log, clock=time, launch_s: float = LAUNCH_S) -> bool:
    """遊戲沒開就從 Steam 啟動，等連得上，再走到任務畫面。回傳遊戲是不是這次開的。失敗丟 LaunchError。"""
    from . import cli, steam
    state = cli.game_state()
    opened = state == "closed"
    if opened:
        steam.launch_game(log=lambda _m: log("遊戲沒開：從 Steam 啟動遊戲"))
    t0 = clock.time()
    while state != "ok":
        if cli.needs_port_setup(state) and (not opened or clock.time() - t0 > 30):   # 剛啟動的前幾秒還看不出來
            raise LaunchError(cli.game_hint(state).replace("\n", ""))
        if clock.time() - t0 > launch_s:
            raise LaunchError(f"{int(launch_s)} 秒內連不上遊戲：{cli.game_hint(state)}".replace("\n", ""), retry=True)
        clock.sleep(2.0)
        state = cli.game_state()
    if opened:
        log(f"已連上遊戲（{clock.time() - t0:.0f} 秒）")
    page = Page()
    try:
        goto_quest(page, log, fresh=opened, clock=clock)
    finally:
        page.close()
    clock.sleep(2.0)                                 # 任務畫面淡入
    return opened


def snapshot(path) -> bool:
    """存一張遊戲目前的畫面（走不到任務畫面時留著查原因）。連不上就算了。"""
    try:
        import cv2
        from .ui import cdp
        g = cdp.Game()
        try:
            return bool(cv2.imwrite(str(path), g.screenshot(), [cv2.IMWRITE_JPEG_QUALITY, 85]))
        finally:
            g.close()
    except Exception:  # noqa: BLE001
        return False


def open_or_restart(log, out, restart: bool) -> bool:
    """open_game；失敗時存截圖（out/launch_failed_1.jpg）。restart（排程，沒有人在旁邊）：把遊戲關掉重開再試一次，
    還是不行就關掉遊戲（不留著卡住的畫面）再丟 LaunchError。不是重開能解決的（LaunchError.retry 是 False）直接丟。"""
    from . import steam
    try:
        return open_game(log)
    except LaunchError as e:
        snapshot(out / "launch_failed_1.jpg")
        if not (restart and e.retry):
            raise
        log(f"!! {e}：關掉遊戲重開，再試一次")
    quiet = lambda _m: None
    try:
        steam.close_game(log=quiet)
    except (steam.SteamError, OSError) as e:
        raise LaunchError(str(e), retry=True) from e
    try:
        open_game(log)
    except LaunchError:
        snapshot(out / "launch_failed_2.jpg")
        try:
            steam.close_game(log=quiet)
        except (steam.SteamError, OSError):
            pass
        raise
    return True
