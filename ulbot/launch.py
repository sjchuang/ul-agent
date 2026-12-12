"""開啟遊戲並走到任務畫面（ulbot start --launch、視窗介面的排程用）。

流程（2026-12-12 實機確認）：
    Steam 啟動遊戲 → 標題畫面（場景 Unlight，「Click to Start」）按一下 → PreBoot / Boot → 大廳（Lobby）。
    大廳一進去可能連續跳出幾個「Information」視窗（成就獎勵、補償）：按它的 OK（材質 lobby_info_btn）直到沒有。
    再按 QUEST（btn_quest）→ 任務畫面（Quest）。
遊戲本來就開著時從目前的畫面接著走；不是標題 / 大廳 / 任務畫面（例如你正在對戰、編輯牌組）就不動它。
只按上面這幾個按鈕，別的視窗不碰（等到逾時就放棄）。
"""
from __future__ import annotations

import json
import time

LAUNCH_S = 240          # 從啟動到連得上遊戲，最多等這麼久（Steam 登入、更新都算在內）
NAV_S = 180             # 連上之後走到任務畫面，最多等這麼久
OTHER_S = 20            # 遊戲本來就開著、停在別的畫面：等這麼久還是沒變就放棄（不打擾正在玩的人）
BLOCKED_S = 30          # 大廳有不認得的視窗擋著：等這麼久就放棄

_NAV_JS = r"""(() => {
  if (typeof game === 'undefined' || !game.scene) return 'null';
  const act = game.scene.getScenes(true).map(s => s.scene.key);
  const out = {active: act, title: null, ok: [], quest: null, ready: false, blockers: 0};
  const vis = o => !!(o && o.scene && o.visible && o.active);
  const u = game.scene.getScene('Unlight');
  if (act.includes('Unlight') && u && vis(u.title) && u.input.enabled && u.cameras.main.alpha === 1)
    out.title = {x: Math.round(u.title.x), y: Math.round(u.title.y)};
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
})()"""


class LaunchError(Exception):
    """開不了遊戲或走不到任務畫面（訊息給使用者看）。"""


class Page:
    """和遊戲的連線：讀狀態（iframe）與點擊（頁面）。遊戲還在載入時連不上，state 回傳 None。"""

    def __init__(self):
        self.gs = self.g = None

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
        for c in (self.g, self.gs):
            try:
                if c is not None:
                    (c.close if hasattr(c, "close") else c.ws.close)()
            except Exception:  # noqa: BLE001
                pass


def goto_quest(page, log, fresh: bool, clock=time, nav_s: float = NAV_S) -> None:
    """從目前的畫面走到任務畫面。fresh：遊戲是這次才開的（任何畫面都等到底）。走不到丟 LaunchError。"""
    t0 = clock.time()
    said, steady, other, blocked, pressed = None, 0, None, None, 0.0
    while clock.time() - t0 < nav_s:
        st = page.state()
        now = clock.time()
        if st is None:                               # 還在載入
            clock.sleep(1.0)
            continue
        act = st["active"]
        where = "quest" if "Quest" in act else "title" if st["title"] else "lobby" if "Lobby" in act else "other"
        if where != said and where != "other":
            log({"quest": "已在任務畫面", "title": "標題畫面 → Click to Start", "lobby": "大廳"}[where])
            said = where
        if where == "quest":
            return
        if where == "other":
            # 剛按完按鈕的轉場、載入也會走到這裡：只有遊戲本來就開著、而且一直停在別的畫面才放棄
            other = other or now
            if not fresh and said is None and now - other > OTHER_S:
                raise LaunchError(f"遊戲停在別的畫面（{'、'.join(a for a in act if a not in ('Session', 'Loader', 'MainAAssets', 'Bug')) or '?'}），"
                                  "不是標題 / 大廳 / 任務畫面：不動它")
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
                    raise LaunchError("大廳有不認得的視窗擋著，沒有去按它：請自己關掉後再試")
            clock.sleep(0.5)
            continue
        blocked = None
        steady += 1                                  # 連續幾次都沒有視窗才按 QUEST（視窗是一個接一個跳出來的）
        if steady >= 3 and now - pressed > 5:
            log("大廳 → QUEST")
            page.click(st["quest"]["x"], st["quest"]["y"])
            pressed = now
        clock.sleep(0.5)
    raise LaunchError(f"{int(nav_s)} 秒內沒有走到任務畫面")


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
            raise LaunchError(f"{int(launch_s)} 秒內連不上遊戲：{cli.game_hint(state)}".replace("\n", ""))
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
