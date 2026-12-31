"""對戰自動操作（CDP + perception + brain）。

.venv/bin/python -m ulbot.ui.bot <log_dir> <秒數上限> <隊伍 chara_card_id,...>
非對戰畫面只截圖記錄，不點擊。
"""
from __future__ import annotations

import collections
import sys
import time
from pathlib import Path

import cv2

from . import brain as B
from . import perception as P
from . import questmap as Q
from . import movebrain as M
from . import gamestate as G
from .cdp import LOST, Game
from ..data import ARW, SWD
from ..paths import user_file

OK_BTN = (568, 630)
# 遊戲 MovePhaseA 的按鈕：select_back (296,259) 是左邊的箭頭、select_front (464,259) 是右邊（2026-11-29 從遊戲資料確認；先前左右弄反）
MOVE_BTNS = {"forward": (464, 258), "stay": (352, 258), "change": (408, 258), "back": (296, 258)}
CHANGE_OK = {2: [(282, 388), (475, 388)], 1: [(378, 388)]}
NEUTRAL = (700, 330)
MAP_STABLE_S = 2.4      # 任務地圖要連續出現這麼久才選路（剛切過來時還點不到）
STALE_S = 90            # 任務中這麼久沒看到對戰 / 地圖 / 結算：任務其實已結束（戰鬥結束動畫約 35–45 秒）
ERROR_BOX = (230, 260, 530, 360)     # 遊戲的「錯誤」視窗標題（和伺服器斷線：「再接続中です」→「請重新連線」）
SHOT_QUALITY = 85       # 紀錄資料夾截圖的 JPEG 品質
HAND_SHOWN = (180, 750)  # 手牌的中心 x 在這個範圍才看得到、點得到（畫面寬 760；其餘在別頁）
ERROR_UNLOCK_S = 15     # 「錯誤」視窗這麼久沒消失就解除輸入鎖定，讓使用者自己按重新連線
ERROR_RESTART_S = 180   # 排程執行（沒有人在旁邊）：「錯誤」視窗這麼久沒消失就重開遊戲


class Disconnected(Exception):
    """「錯誤」視窗一直沒消失、也沒有人處理：由 cli.Runner.relaunch 重開遊戲。"""


class Bot:
    restart_after = None        # 「錯誤」視窗超過幾秒就丟 Disconnected（None = 一直等人處理）

    def __init__(self, out: Path, party: list[int]):
        self.g = Game()
        try:
            self.gs = G.GameState()          # 直接讀遊戲資料（角色、狀態、手牌）；連不上就退回畫面辨識
        except Exception as e:  # noqa: BLE001
            self.gs = None
            print(f"gamestate unavailable: {e}")
        self.out = out
        self.party = [B.chara(i) for i in party]
        self.logf = open(out / "log.txt", "a", encoding="utf-8")
        from ..journal import Journal
        self.jr = Journal(out / "game.jsonl")          # 結構化紀錄（ulbot log 分析用）
        _click = self.g.click

        def click(x, y, *a, **k):
            self.jr.write("action", x=x, y=y, by=sys._getframe(1).f_code.co_name)
            return _click(x, y, *a, **k)
        self.g.click = click
        self.k = 0
        self.route = None             # 選路方式（None = 每次選路時讀設定 route；測試可以直接指定）
        self._id_cache = {}
        self._foe_cache = {}
        self._res_cache = {}
        self.roster = {}          # 角色名稱 → 辨識到的 chara_card_id
        self.foe_moves = self._load_foe_moves()   # 對手名稱 → [(蓋牌張數, 位移)]，跨任務累積
        self._last_move = None
        self._foe_atk = None             # 對手上一次攻擊：{foe, turn, type}
        self.pos = None

    def log(self, s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        self.logf.write(line + "\n")
        self.logf.flush()

    def read(self, im) -> dict | None:
        """畫面（階段、OK 鈕）+ 遊戲資料（其餘全部）。"""
        st = P.read_state(im)
        if st is None or self.gs is None:
            return st
        try:
            gs = self.gs.read()
        except LOST:
            raise                              # 遊戲畫面（iframe）重新整理了：交給上層重新連線
        except Exception as e:  # noqa: BLE001
            self.log(f"  !! gamestate {type(e).__name__}: {e}")
            return st
        return G.overlay(st, gs) if gs else st

    def set_states(self, st):
        """把雙方身上的異常狀態交給沙盒。"""
        from . import sim
        gs = st.get("gs")
        sim.STATES = {c["id"]: G.engine_states(c["state"]) for c in (gs["me"] + gs["foe"]) if c and c["state"]} if gs else {}
        sim.WEAPONS = {c["id"]: G.weapon_bonus(c.get("weapon")) for c in (gs["me"] + gs["foe"]) if c} if gs else {}
        sim.TRAPS = list(gs.get("traps") or []) if gs else []
        sim.TEAMS = {"me": [c["id"] for c in gs["me"] if c], "foe": [c["id"] for c in gs["foe"] if c]} if gs else {}
        sim.TURN = max(1, int(st.get("turn") or 1))
        if sim.TRAPS != getattr(self, "_last_traps", None):
            self.log(f"  陷阱：{sim.TRAPS}")
        self._last_traps = list(sim.TRAPS)
        if sim.STATES and sim.STATES != getattr(self, "_last_states", None):
            self.log(f"  狀態：{ {c['id']: c['state'] for c in gs['me'] + gs['foe'] if c and c['state']} }")
        self._last_states = dict(sim.STATES)

    def save(self, tag: str, im):
        """存一張截圖到這次的紀錄資料夾（給人看、事後查問題）。
        用 JPEG：檔案約 PNG 的 1/6。程式從截圖讀的只有對戰階段、OK 鈕、距離、是不是任務地圖，
        這些在 1544 張歷史截圖上 JPEG 和 PNG 讀出來完全一樣（牌和數字讀遊戲資料，已記在 game.jsonl）。"""
        self.k += 1
        cv2.imwrite(str(self.out / f"{self.k:04d}_{tag}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, SHOT_QUALITY])

    def shot(self, tag=None):
        self.g.move(*NEUTRAL)
        time.sleep(0.2)
        im = self.g.screenshot()
        if tag:
            self.save(tag, im)
        return im

    def me(self, st, im=None) -> dict:
        """目前上場的角色：從畫面的名稱與技能列辨識（任何牌組都適用）；辨識失敗才退回設定的隊伍。"""
        cur = G.current(st["gs"]["me"]) if st.get("gs") else None
        if cur:
            try:
                return B.chara(cur["id"])
            except AssertionError:
                pass
        if im is not None:
            from . import names as N
            x0, y0, x1, y1 = N.NAME_BOX
            key = (im[y0:y1, x0:x1].tobytes(), st.get("my_max"))
            if key not in self._id_cache:
                r = N.identify(im, st.get("my_max"))
                card = r["card"] if r else None
                self._id_cache[key] = B.chara(card["id"]) if card else None
                if card:
                    self.roster[card["name"]] = card["id"]
                self.log(f"  identify: {card and (card['id'], card['name'], 'Lv' + str(card['lv']), card['feats'])} "
                         f"score={r and round(r['name_score'], 2)}")
            if self._id_cache[key]:
                return self._id_cache[key]
        for c in self.party:
            if c["hp"] == st.get("my_max"):
                return c
        return self.party[0]

    def sim_ctx(self, st, me) -> dict | None:
        """引擎精算所需的資料：我方 / 敵方角色卡 id、HP、敵方已翻開的牌。辨識不到敵人就退回估算。"""
        from . import names as N
        from . import sim
        self.set_states(st)
        cur = G.current(st["gs"]["foe"]) if st.get("gs") else None
        if cur and "id" in me:
            others = [c for c in st["gs"]["foe"] if c and c is not cur]
            return {"my_id": me["id"], "foe_id": cur["id"], "my_hp": st.get("my_hp"), "foe_hp": st.get("foe_hp"),
                    "foe_plays": [x for x in (sim.card_id(c) for c in st.get("foe_cards", [])) if x],
                    # 對手只剩這一隻：打倒就結束戰鬥，手牌不會帶到下一場
                    "foe_last": all((c.get("hp") or 0) <= 0 for c in others)}
        im = self.g.screenshot()
        x0, y0, x1, y1 = N.FOE_NAME_BOX
        key = (im[y0:y1, x0:x1].tobytes(), st.get("foe_max"))
        if key not in self._foe_cache:
            r = N.identify_foe(im, st.get("foe_max"))
            self._foe_cache[key] = r["card"] if r else None
            c = self._foe_cache[key]
            self.log(f"  foe: {c and (c['id'], c['name'], 'HP' + str(c['hp']), c['feats'])} score={r and round(r['name_score'], 2)}")
        foe = self._foe_cache[key]
        if not foe or "id" not in me:
            return None
        return {"my_id": me["id"], "foe_id": foe["id"], "my_hp": st.get("my_hp"), "foe_hp": st.get("foe_hp"),
                "foe_plays": [x for x in (sim.card_id(c) for c in st.get("foe_cards", [])) if x]}

    def _counts(self) -> tuple[int, int] | None:
        """(手牌張數, 桌上我方張數)，直接讀遊戲資料；讀不到回傳 None。"""
        if self.gs is None:
            return None
        try:
            r = self.gs.read()
        except Exception:  # noqa: BLE001
            return None
        return (len(r["hand"]), len(r["my_table"])) if r else None

    def _settle(self, quiet: float = 0.15, timeout: float = 1.5, step: float = 0.03):
        """等我方的牌停下來：位置連續 quiet 秒沒有變化（出牌、補位的動畫約 0.1 秒，相鄰兩格最多隔 0.05 秒）。
        讀不到遊戲資料時改等固定時間。"""
        if self.gs is None:
            time.sleep(0.45)
            return
        end = time.time() + timeout
        last, since = None, time.time()
        while time.time() < end:
            try:
                r = self.gs.read()
            except Exception:  # noqa: BLE001
                time.sleep(0.45)
                return
            pos = [(c["x"], c["y"], c["r"]) for c in r["mine"]] if r else None
            now = time.time()
            if pos != last:
                last, since = pos, now
            elif now - since >= quiet:
                return
            time.sleep(step)

    def _hand(self) -> list | None:
        """目前的手牌（位置已經停下來）。直接讀遊戲資料，不必截圖；讀不到才用畫面辨識。"""
        if self.gs is not None:
            self._settle(quiet=0.06)
            try:
                r = self.gs.read()
                if r:
                    return r["hand"]
            except Exception:  # noqa: BLE001
                pass
        st = self.read(self.shot())
        return st["hand"] if st else None

    def _show_card(self, find):
        """手牌超過一頁（9 張）時，把要出的牌翻到看得到的那一頁。find(手牌) 回傳那張牌；回傳翻頁後的牌。
        翻不過去就回傳 None（牌在畫面外，點了也沒有用）。"""
        for _ in range(6):
            hand = self._hand()
            h = find(hand) if hand else None
            if h is None:
                return None
            cx = h["x"] + 27
            if HAND_SHOWN[0] <= cx <= HAND_SHOWN[1]:
                return h
            try:
                page = ((self.gs.read() if self.gs is not None else None) or {}).get("page") or {}
            except LOST:
                raise
            except Exception:  # noqa: BLE001
                page = {}
            arrow = page.get("prev" if cx < HAND_SHOWN[0] else "next")
            if not arrow:
                return None
            if not page.get("sliding"):
                self.g.click(arrow["x"], arrow["y"], hover=0.05)
            time.sleep(0.25)                   # 滑動 0.15 秒；_hand 會再等牌停下來
        return None

    def play(self, card, flip: bool) -> bool:
        """在目前手牌中找到同樣的牌，讓需要的那一面朝上後打出。
        每次都重新讀取（出牌後手牌會往左補位）；打出後確認牌真的離開手牌，沒有就重試一次。
        手上的牌已經翻過面（例如上一次只翻面沒打出）也認得：比對兩面，朝上的不是要的那面才翻。

        不用固定的等待時間：點下去後一看到牌離開手牌就繼續，再等所有牌停下來（補位完成）才找下一張。"""
        want = card["down"] if flip else card["up"]
        faces = {(tuple(card["up"]), tuple(card["down"]) if card["down"] else None)}
        if card["down"]:
            faces.add((tuple(card["down"]), tuple(card["up"])))

        def find(hand):
            """同樣的牌有好幾張時，先用看得到的那張（不用翻頁）。"""
            same = [h for h in hand if h["event"] == card["event"]
                    and (tuple(h["up"]), tuple(h["down"]) if h["down"] else None) in faces]
            return next((h for h in same if HAND_SHOWN[0] <= h["x"] + 27 <= HAND_SHOWN[1]), same[0] if same else None)
        for attempt in range(2):
            hand = self._hand()
            if hand is None:
                return False
            h = find(hand)
            if h is None:
                self.log(f"  !! card not found {card['up']} {card['down']}")
                return False
            if not HAND_SHOWN[0] <= h["x"] + 27 <= HAND_SHOWN[1]:
                h = self._show_card(find)
                if h is None:
                    self.log(f"  !! 手牌翻不到這張牌的那一頁：{card['up']} {card['down']}")
                    self.jr.write("note", what="page_failed", card=card, flip=flip)
                    return False
            before = self._counts()
            cx = h["x"] + 27
            turn = tuple(h["up"]) != tuple(want)
            if attempt == 0:
                label = f"{card['event'] or ''}{want}" + (" (flip)" if turn else "")
            if turn:
                self.g.move(cx, 511)
                time.sleep(0.35)
                self.g.click(cx, 511, hover=0.05)
                time.sleep(0.5)
            self.g.click(cx, 482)
            if before is None:                     # 讀不到遊戲資料：沒辦法確認，照舊當作成功
                time.sleep(0.45)
                self.log(f"  play {label}")
                return True
            end = time.time() + 2.0                # 通常放開滑鼠後 0.1 秒內牌就離開手牌，偶爾要 1 秒
            while time.time() < end:
                time.sleep(0.03)
                after = self._counts()
                if after and after != before:      # 抽牌卡打出後手牌會變多，所以只看「有沒有變」
                    self.g.move(*NEUTRAL)
                    self._settle()
                    self.log(f"  play {label}" + ("（重試後成功）" if attempt else ""))
                    return True
            self.log(f"  !! 出牌沒有成功：{label} 還在手上" + ("，重試一次" if attempt == 0 else "，放棄這張"))
            self.jr.write("note", what="play_failed", card=card, flip=flip, attempt=attempt)
        return False

    def fmt(self, st):
        f = lambda c: (c["event"] or "") + f"{c['up'][0]}{c['up'][1]}" + (f"/{c['down'][0]}{c['down'][1]}" if c["down"] else "")
        return (f"T{st['turn']} {st['phase']}#{st['seg']} d={st['dist']} hp={st['my_hp']}/{st['my_max']} foe={st['foe_hp']} "
                f"res={st['res_hp']} hand=[{' '.join(f(c) for c in st['hand'])}]")

    # ---------------- 移動階段 ----------------
    RES_NAME_BOXES = [(185, 648, 300, 668), (355, 648, 470, 668)]

    def foe_chara(self, st) -> dict | None:
        ctx = self.sim_ctx(st, {"id": 0})
        try:
            return B.chara(ctx["foe_id"]) if ctx else None
        except AssertionError:
            return None

    def ailment_threat(self, st, mine) -> bool:
        """這場戰鬥之後有沒有可能中異常狀態：對手還活著的角色（含後備）有會上狀態的技能，或我方角色的技能會加在自己身上。
        辨識不到角色就當作有。"""
        def ch(c):
            try:
                return B.chara(c["id"])
            except AssertionError:
                return None
        if st.get("gs"):
            foes = [ch(c) for c in st["gs"]["foe"] if c and (c.get("hp") or 0) > 0]
            own = [ch(c) for c in st["gs"]["me"] if c and (c.get("hp") or 0) > 0]
        else:
            foes, own = [self.foe_chara(st)], ([ch(mine)] if mine else [])
        return any(B.inflicts_ailment(f) for f in foes) or any(B.inflicts_ailment(o, on_self=True) for o in own if o)

    def reserves(self, st, im) -> list[dict]:
        """活著的後備角色：[{slot, hp, chara}]。上過場的用當時辨識到的卡；沒上過場的依名稱取 HP 最接近的版本。"""
        from . import names as N
        out = []
        if st.get("gs"):
            cur = G.current(st["gs"]["me"])
            rest = sorted((c for c in st["gs"]["me"] if c and c is not cur), key=lambda c: c.get("x") or 0)
            for slot, c in enumerate(rest):
                if c["hp"] > 0:
                    try:
                        out.append({"slot": slot, "hp": c["hp"], "chara": B.chara(c["id"])})
                    except AssertionError:
                        out.append({"slot": slot, "hp": c["hp"], "chara": None})
            return out
        for slot, hp in enumerate(st.get("res_hp") or []):
            if not hp:
                continue
            x0, y0, x1, y1 = self.RES_NAME_BOXES[slot]
            crop = im[y0:y1, x0:x1]
            key = crop.tobytes()
            if key not in self._res_cache:
                m = N.text_mask(255 - crop)
                nm = sorted({c["name"] for c in N.cards().values() if c["kind"] == 0})
                sc = sorted(((N.score(m, n, sizes=(12, 13, 14, 15)), n) for n in nm), reverse=True)
                self._res_cache[key] = sc[0][1] if sc and sc[0][0] > 0.5 else None
            name = self._res_cache[key]
            chara = None
            if name:
                cid = self.roster.get(name)
                if cid is None:
                    cands = [c for c in N.cards().values() if c["name"] == name and c["kind"] == 0 and c["hp"] >= hp]
                    cid = min(cands, key=lambda c: (c["hp"], c["id"]))["id"] if cands else None
                chara = B.chara(cid) if cid else None
            out.append({"slot": slot, "hp": hp, "chara": chara})
        return out

    def dist_under_dialog(self, im) -> int | None:
        """換角視窗會蓋住距離文字：遠距離時綠色弧線會露在視窗左側；近 / 中距離看戰鬥紀錄最後一行。"""
        from . import names as N
        if self.gs is not None:
            try:
                gs = self.gs.read()
                if gs and gs.get("dist"):
                    return gs["dist"]
            except Exception:  # noqa: BLE001
                pass
        hsv = cv2.cvtColor(im[176:200, 60:165], cv2.COLOR_BGR2HSV)
        if float(((hsv[..., 0] > 40) & (hsv[..., 0] < 80) & (hsv[..., 1] > 120) & (hsv[..., 2] > 120)).mean()) > 0.02:
            return 3
        logm = N.text_mask(im[560:648, 166:500])
        best = None
        for d, word in ((1, "近距離"), (2, "中距離"), (3, "遠距離")):
            for size in (11, 12, 13):
                t = N.render(word, size)
                r = cv2.matchTemplate(logm, t, cv2.TM_CCOEFF_NORMED)
                ys, xs = (r > 0.6).nonzero()
                for y, x in zip(ys, xs):
                    cand = (int(y) // 6, float(r[y, x]), d)      # 越下面的行越新；同一行取分數最高的
                    if best is None or cand > best:
                        best = cand
        return best[2] if best else None

    def _my_table(self):
        """桌上我方的牌（直接讀遊戲資料；讀不到才用畫面辨識）。回傳 [(x 左緣, 朝上的面 (種類, 點數) 或 None)...]。"""
        if self.gs is not None:
            try:
                r = self.gs.read()
                if r is not None:
                    return [(k["x"], tuple(k["up"]) if k.get("up") else None) for k in r["my_table"]]
            except Exception:  # noqa: BLE001
                pass
        return [(c["x"], None) for c in (P.read_row(self.shot(), 338) or [])]

    def retract(self, faces=None):
        """把桌上的牌收回手上。faces = 只收回這些面（[(種類, 點數)...]，例如移動牌）；None = 全部收回。
        點牌的上緣（y=350）：牌的正中間 hover 時會出現旋轉鈕，點到會變成翻面。
        每點一次確認桌上真的少了一張，沒少就停（不重複亂點）。"""
        want = list(faces) if faces is not None else None
        for _ in range(8):
            table = self._my_table()
            if want is None:
                pick = table[0] if table else None
            else:
                pick = next((t for t in table if t[1] is not None and t[1] in want), None)
            if pick is None:
                return
            self.g.move(*NEUTRAL)
            time.sleep(0.1)
            self.g.click(pick[0] + 27, 350, hover=0.05)
            time.sleep(0.5)
            after = self._my_table()
            if len(after) >= len(table):
                self.log(f"  !! 收回失敗（桌上仍有 {len(after)} 張），不再重試")
                self.jr.write("note", what="retract_failed", left=len(after))
                return
            if want is not None:
                want.remove(pick[1])

    def do_change(self, st, me, foe, res, want_slot: int):
        alive = [r["slot"] for r in res]
        self.g.click(*MOVE_BTNS["change"])
        time.sleep(0.3)
        self.g.click(*OK_BTN)
        for _ in range(40):                      # 換角視窗要等雙方移動結算後才出現
            time.sleep(0.5)
            im = self.shot()
            oks = P.find_buttons(im, "change_ok", (170, 370, 590, 410))
            if not oks:
                continue
            self.shot("change_dialog")
            d = self.dist_under_dialog(im) or st["dist"] or 2
            cards = [c for c in st["hand"] if not B.is_util(c)]
            vals = {"stay": M.chara_value(me, foe, d, cards, st.get("my_hp"), st.get("foe_hp"))["value"]}
            for r in res:
                if r["chara"]:
                    vals[r["slot"]] = M.chara_value(r["chara"], foe, d, cards, r["hp"], st.get("foe_hp"))["value"]
                    vals[r["slot"]] += M.hp_preserve(st.get("my_hp"), st.get("my_max") or me.get("hp"),
                                                     r["hp"], r["chara"].get("hp"))
                    if M.PREFER and r["chara"].get("id") == M.PREFER:
                        vals[r["slot"]] += 50.0          # 測試用：ULBOT_PREFER 強制換上
            best = max(vals, key=lambda k: vals[k])
            self.log(f"  change dialog: 實際距離={d} 各角色價值={ {k: round(v, 2) for k, v in vals.items()} }")
            self.jr.write("decision", phase="change_dialog", dist=d, values=vals, want=want_slot)
            if best == "stay" and (st.get("my_hp") or 0) > 3:
                self.g.click(575, 108)           # 依實際距離，原角色比較好 → 關掉視窗不換
                self.log("  change dialog: 不換（關閉視窗）")
            else:
                slot = best if best != "stay" else want_slot
                pos = oks[min(alive.index(slot), len(oks) - 1)]
                self.g.click(*pos)
                self.log(f"  change dialog: 換上後備 {slot} → click {pos}")
            time.sleep(1.5)
            self.shot("after_change")
            return
        self.log("  !! change dialog not found")

    def do_move(self, st):
        # 1. 先打出抽牌卡，重讀手牌
        gs = st.get("gs")
        mine = G.current(gs["me"]) if gs else None
        bad = bool(mine and G.has_bad(mine["state"]))
        dark = bool(mine and any(s["type"] == "dark" for s in mine["state"]))
        threat = None       # 之後有沒有可能中異常狀態（手上有聖水才需要算）
        for c in list(st["hand"]):
            e = c["event"]
            hurt_now = (st.get("my_hp") or 99) < (st.get("my_max") or 0)
            if e == "CURE" and not bad and threat is None:
                threat = self.ailment_threat(st, mine)
                if not threat:
                    self.log("  聖水：對手沒有會上異常狀態的技能，不留，直接打掉換新牌")
            if e == "DRAW" or e == "BREAK" or (e == "CURE" and (bad or not threat)) or (e == "HEAL" and hurt_now and not dark):
                if self.play(c, False):
                    if e == "HEAL":
                        st["my_hp"] = min(st.get("my_max") or 99, (st.get("my_hp") or 0) + c["up"][1])
                time.sleep(0.8)
        im = self.shot()
        st = self.read(im) or st
        me = self.me(st, im)
        self.set_states(st)
        foe = self.foe_chara(st)
        res = self.reserves(st, im)
        hurt = (st.get("my_hp") or 99) < (st.get("my_max") or 0)
        # 2-3. 各角色 × 各距離的價值 → 換角或移動
        g0 = st.get("gs") or {}
        foe_n0 = (g0.get("foe_backs") or 0) + len(g0.get("foe_table") or [])      # 對手已經先蓋好的牌
        fkey = foe["name"] if foe else "?"
        hist = self.foe_moves.get(fkey, [])
        la = self._foe_atk
        last_atk = la["type"] if la and foe and la["foe"] == foe.get("id") and la["turn"] == st["turn"] - 1 else None
        plan = M.plan_move(st, me, foe, res, foe_n=foe_n0, last_atk=last_atk)
        self.log(f"    對手已蓋 {foe_n0} 張，上回合攻擊 {last_atk or '?'} → 停留時最後距離機率 {plan['stay_probs']}")
        for o in plan["moves"] + plan["changes"]:
            dt = o.get("detail") or {}
            self.log(f"    {o['kind']} {o.get('target', o.get('name'))}: {o['score']:.2f} {o.get('dir', '')} mp={o.get('mp')} "
                     f"{o['feats']} 距離機率 {dt.get('probs')} 預期受傷 {dt.get('threat', 0):.1f} 倒下 {dt.get('dead', 0):.2f}")
        ch = plan["choice"]
        self.jr.write("decision", phase="move", turn=st["turn"], dist=st["dist"], me=me.get("id"),
                      foe=foe and foe.get("id"), foe_n=foe_n0, last_atk=last_atk, hist=hist,
                      options=[{k: o.get(k) for k in ("kind", "target", "dir", "slot", "name", "score", "mp", "feats")}
                               | {"plays": [(c, fl) for c, fl in o.get("plays", [])],
                                  "detail": {k: v for k, v in (o.get("detail") or {}).items() if k != "feats"}}
                               for o in plan["moves"] + plan["changes"]],
                      choice={k: ch.get(k) for k in ("kind", "target", "dir", "slot", "name", "score")} if ch else None)
        emergency = B.want_change(st)
        if ch is None or (emergency is not None and ch["kind"] != "change"):
            if emergency is not None:
                ch = {"kind": "change", "slot": emergency, "name": "?", "score": 0}
        if ch is None:
            self.g.click(*MOVE_BTNS["stay"])
            self.g.click(*OK_BTN)
            return
        if ch["kind"] == "change":
            self.log(f"  決定：換角 → {ch.get('name')}（後備 {ch['slot']}）")
            self.do_change(st, me, foe, res, ch["slot"])
            return
        self.log(f"  決定：{ch['dir']} 目標距離 {ch['target']} 技能 {ch['feats']}")
        _f = lambda c, fl: (c["event"] or "") + "%s%d" % ((c["down"] if fl else c["up"])[0], (c["down"] if fl else c["up"])[1])
        if ch.get("move_plays") or ch.get("feat_plays"):
            self.log("    出牌用途：" + "；".join(x for x in (
                ("移動 " + " ".join(_f(c, fl) for c, fl in ch.get("move_plays", []))) if ch.get("move_plays") else "",
                (f"發動 {ch['feats'][0]} 的條件 " + " ".join(_f(c, fl) for c, fl in ch.get("feat_plays", [])))
                if ch.get("feat_plays") else "") if x))
        for c, fl in ch["plays"]:
            self.play(c, fl)
        self.g.click(*MOVE_BTNS[ch["dir"]])
        # 4. 看對手蓋了幾張牌，估計最後距離；移動點數不夠對抗就收回，改選換角或停留
        n = foe_n0                       # 對手通常在我方出牌前就蓋好了；再看一下有沒有加牌（連續 3 次不變就停）
        same = 0
        for _ in range(12):
            time.sleep(0.25)
            g2 = self.gs.read() if self.gs is not None else None
            n2 = max(n, (g2["foe_backs"] + len(g2["foe_table"])) if g2 else M.count_backs(self.g.screenshot()))
            same = same + 1 if n2 == n else 0
            n = n2
            if same >= 3:
                break
        d = st["dist"] or 2
        pred = M.likely_distance(d, ch["dir"], ch["mp"], n, last_atk)
        if n > 0 and pred != ch["target"] and ch["dir"] != "stay":
            # 對手又多蓋了牌：先試著從手上補移動牌（同方向）來抵銷，補不到才收回
            played = {id(c) for c, _ in ch["plays"]}
            extra = []
            for v, i, flip in M.movers([c for c in st["hand"] if not B.is_util(c)]):
                c = [c for c in st["hand"] if not B.is_util(c)][i]
                if id(c) in played:
                    continue
                extra.append((c, flip, v))
                if M.likely_distance(d, ch["dir"], ch["mp"] + sum(x[2] for x in extra), n, last_atk) == ch["target"]:
                    break
            if extra and M.likely_distance(d, ch["dir"], ch["mp"] + sum(x[2] for x in extra), n, last_atk) == ch["target"]:
                for c, flip, v in extra:
                    self.play(c, flip)
                ch["mp"] += sum(x[2] for x in extra)
                ch.setdefault("move_plays", []).extend((c, flip) for c, flip, _ in extra)
                self.log(f"  對手多蓋了牌 → 補移動牌 {[(c['down'] if fl else c['up']) for c, fl, _ in extra]}，移動點數 {ch['mp']}")
                self.jr.write("decision", phase="move_add", added=[(c, fl) for c, fl, _ in extra], mp=ch["mp"], foe_n=n)
                pred = ch["target"]
        self.log(f"  對手蓋牌 {n} 張，上回合攻擊 {last_atk or '?'} → 預估最後距離 {pred}")
        mine = {"forward": -ch["mp"], "back": ch["mp"]}.get(ch["dir"], 0)
        self._last_move = {"d": d, "mine": mine, "n": n, "foe": fkey}
        if n > 0 and pred != ch["target"] and ch["dir"] != "stay":
            cards = [c for c in st["hand"] if not B.is_util(c)]
            cur = M.chara_value(me, foe, pred, cards, st.get("my_hp"), st.get("foe_hp"))["value"] + M.stay_heal(st, "stay")
            alt = [(M.chara_value(r["chara"], foe, pred, cards, r["hp"], st.get("foe_hp"))["value"] - 0.3, r)
                   for r in res if r["chara"]]
            best_alt = max(alt, key=lambda x: x[0]) if alt else None
            self.log(f"  移動點數不足以到達目標 → 收回移動牌；停留回血={cur:.2f} 換角={best_alt and (round(best_alt[0], 2), best_alt[1]['chara']['name'])}")
            self.jr.write("decision", phase="move_retract", predicted=pred, stay=cur,
                          change=best_alt and {"score": best_alt[0], "slot": best_alt[1]["slot"]})
            if best_alt and best_alt[0] > cur + M.change_margin(st, "stay"):
                self.retract()                   # 換角：全部收回
                self._last_move = None
                self.do_change(st, me, foe, res, best_alt[1]["slot"])
                return
            # 停留：只收回移動牌，技能的條件牌留在桌上（移動階段技能照樣發動）
            mv_faces = [tuple(c["down"] if fl else c["up"]) for c, fl in ch.get("move_plays", [])]
            self.retract(mv_faces if mv_faces else None)
            self._last_move["mine"] = 0
            self.g.click(*MOVE_BTNS["stay"])
            time.sleep(0.3)
        self.shot("pre_ok_move")
        self.g.click(*OK_BTN)

    # v2：舊的 foe_moves.json 是在前進 / 後退按鈕弄反時記的（反推的對手位移是錯的），不再使用
    FOE_MOVES_FILE = user_file(Path(__file__).resolve().parent / "foe_moves_v2.json")

    def _load_foe_moves(self) -> dict:
        import json
        try:
            return {k: [tuple(x) for x in v] for k, v in json.loads(self.FOE_MOVES_FILE.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError):
            return {}

    def _save_foe_moves(self):
        import json
        self.FOE_MOVES_FILE.write_text(json.dumps({k: v[-30:] for k, v in self.foe_moves.items()}, ensure_ascii=False, indent=1),
                                       encoding="utf-8")

    def learn_foe_move(self, st):
        """移動結算後：從實際距離反推對手這回合的位移，記下來供之後預測。"""
        lm, self._last_move = self._last_move, None
        if not lm or not st.get("dist"):
            return
        expect = min(3, max(1, lm["d"] + lm["mine"]))
        mv = st["dist"] - expect
        if lm["n"] == 0 and mv == 0:
            return
        self.foe_moves.setdefault(lm["foe"], []).append((max(lm["n"], 1), mv))
        self._save_foe_moves()
        self.log(f"  對手移動紀錄：蓋 {lm['n']} 張，位移 {mv:+d}（{lm['d']}→{st['dist']}，我方 {lm['mine']:+d}）")

    def do_battle(self, st, phase):
        self.learn_foe_move(st)
        me = self.me(st, self.shot())
        last = st["seg"] == 3
        foe_pts = None
        if phase == "defense":
            for _ in range(14):          # 等敵方攻擊牌翻開
                if st["foe_cards"]:
                    break
                time.sleep(0.5)
                st = self.read(self.shot()) or st
            d = st["dist"] or 2
            valid = "SWD" if d == 1 else "ARW"
            foe_pts = 7 + sum(c["up"][1] for c in st["foe_cards"] if c["up"][0] == valid)
            shown = ((st.get("gs") or {}).get("pts") or {}).get("foe")
            if shown:
                foe_pts = shown                  # 畫面上對手的攻擊合計（含技能、狀態、武器）
            self.log(f"  foe cards {[c['up'] for c in st['foe_cards']]} atk {foe_pts}")
        ctx = self.sim_ctx(st, me)
        if phase == "defense" and ctx:
            # 下回合預測對手移動用：CPU 會把這類牌全部丟出，留在手上的牌偏另一類
            kinds = collections.Counter(c["up"][0] for c in st["foe_cards"] if c["up"][0] in ("SWD", "ARW"))
            if kinds:
                self._foe_atk = {"foe": ctx["foe_id"], "turn": st["turn"], "type": kinds.most_common(1)[0][0]}
        r = B.choose_battle(st, me, phase, last, foe_pts, ctx)
        self.jr.write("decision", phase=phase, turn=st["turn"], dist=st["dist"], seg=st["seg"], me=me.get("id"),
                      foe=ctx and ctx.get("foe_id"), foe_cards=st.get("foe_cards"), foe_pts=foe_pts,
                      hand=st["hand"], plays=r["plays"], feats=r["feats"], pts=r["pts"], exact=r.get("exact"),
                      errors=(ctx or {}).get("errors"))
        self.log(f"  {phase}: pts={r['pts']} feats={r['feats']} n={len(r['plays'])} "
                 f"engine={r.get('exact')}" + (f" errors={ctx['errors'][:1]}" if ctx and ctx.get("errors") else ""))
        for c, fl in sorted(r["plays"], key=lambda p: p[0].get("x") or 0):    # 由左到右：後面的牌會補位進第一頁，少翻頁
            self.play(c, fl)
        self.shot(f"pre_ok_{phase}")
        self.check_sim(r, phase)
        self.g.click(*OK_BTN)

    def check_sim(self, r, phase):
        """出完牌後，把畫面上的攻防合計和沙盒算的比對（驗證引擎 + 狀態 + 武器是否帶對）。"""
        ex = r.get("exact") or {}
        bp = ex.get("bp")
        if not bp or self.gs is None:
            return
        # 對手攻擊比對「畫面當下」的值：我方防守技能改對手攻擊（時間追獵、因果之輪…）要結算時才生效
        foe_shown = (ex.get("shown") or bp)[0]
        mine = bp[0] if phase == "attack" else bp[1]
        pts = None
        for _ in range(3):                       # 畫面上的合計在牌落定後才更新：不一樣就稍等再讀
            try:
                pts = (self.gs.read() or {}).get("pts")
            except Exception:  # noqa: BLE001
                return
            if not pts or pts.get("me") is None:
                return
            if pts["me"] == mine:
                break
            time.sleep(0.25)
        msg = f"  核對：我方 {phase} 畫面 {pts['me']} / 沙盒 {mine}"
        if phase == "defense" and pts.get("foe") is not None:
            msg += f"；對手攻擊 畫面 {pts['foe']} / 沙盒 {foe_shown}"
            if foe_shown != bp[0]:
                msg += f"（我方技能結算時改成 {bp[0]}）"
            ok = pts["me"] == mine and pts["foe"] == foe_shown
        else:
            ok = pts["me"] == mine
        self.log(msg + ("" if ok else "  !! 不一致"))
        self.jr.write("check", phase=phase, screen=pts, sim=list(bp), shown=list(ex["shown"]) if ex.get("shown") else None,
                      ok=ok, feats=r.get("feats"), plays=r.get("plays"))

    def team_hp_ratio(self, qi: dict) -> float | None:
        """任務中隊伍剩餘 HP 比例（Quest 場景的 chara1_hp..chara3_hp ÷ 角色卡最大 HP）。"""
        hps = [h for h in (qi.get("hp") or []) if h is not None and h >= 0]
        maxes = [c["hp"] for c in self.party if c]
        if not hps or len(hps) != len(maxes) or not sum(maxes):
            return None
        return sum(hps) / sum(maxes)

    def route_mode(self) -> str:
        """選路方式：resources（最多資源）或 fewest（最少打鬥）。設定讀不到就用最多資源。"""
        from . import questdata as QD
        if self.route:
            return QD.route_mode(self.route)
        try:
            from .. import settings
            return QD.route_mode(settings.get("route"))
        except Exception:  # noqa: BLE001
            return "resources"

    def walk_map_data(self) -> bool:
        """用遊戲資料選路（任務格子、相連關係、目前位置都直接讀）。成功走了一步回傳 True；資料不足回傳 False。"""
        from . import questdata as QD
        if self.gs is None:
            return False
        try:
            qi = self.gs.quest_info()
        except Exception:  # noqa: BLE001
            return False
        if not qi or not qi.get("quest_id"):
            return False
        ratio = self.team_hp_ratio(qi)
        mode = self.route_mode()
        p = QD.plan(qi["quest_id"], qi["land"], qi["cleared"], mode, hp_ratio=ratio)
        desc = {k: QD.describe(v) or "空" for k, v in sorted(p["nodes"].items())}
        self.log(f"map(data): quest={qi['quest_id']} land={qi['land']} cleared={qi['cleared']} pos={p['pos']} "
                 f"nodes={desc} path={p['path']} next={p['next']} 選路={QD.ROUTE_MODES[mode]}")
        self.jr.write("map", quest=qi["quest_id"], land=qi["land"], pos=p["pos"], path=p["path"], next=p["next"],
                      hp_ratio=ratio, monster_cost=p.get("monster_cost"), route=mode)
        if mode == "resources" and ratio is not None and ratio < 0.5:
            self.log(f"  隊伍 HP {ratio:.0%}：戰鬥成本提高到 {p.get('monster_cost')}（"
                     + ("沒獎勵的戰鬥能避就避）" if ratio >= 0.3 else "寧可少拿一格獎勵也不打）"))
        if not p["next"]:
            return False
        self.g.click(*p["next"])
        for _ in range(10):
            time.sleep(0.6)
            q2 = self.gs.quest_info() or {}
            if q2.get("land") != qi["land"] or len(q2.get("cleared") or []) != len(qi["cleared"]) \
                    or not Q.is_quest_map(self.g.screenshot()):
                self.pos = p["path"][0]
                self.log(f"map(data): moved to {p['path'][0]}")
                return True
        self.log("map(data): 點了沒有反應")
        return False

    def walk_map(self, im):
        if self.walk_map_data():
            return
        nodes = Q.find_nodes(im)
        if any(r == 0 for r, _ in nodes):
            Q.save_avatar_template(im)                 # 還沒出發：小人在 START，存下這個牌組隊長的造型
        prefer = self.route_mode() != "fewest"
        p = Q.plan(im, prefer, self.pos)
        self.save("map", im)
        desc = {k: v["kind"][0] + ("+" if v["reward"] else "") for k, v in sorted(nodes.items())}
        self.log(f"map: avatar={p['avatar']} nodes={desc} path={p['path']} next={p['next']}")
        if p["next"]:
            targets = [(p["path"][0], p["next"])]
        else:
            # 不知道小人在哪（中途接手）：點不相鄰的節點不會有反應，所以由深到淺逐一試點
            order = sorted(nodes.items(), key=lambda kv: (-kv[0][0], Q.node_cost(kv[1], prefer)))
            targets = [(k, (v["x"], v["y"] + 4)) for k, v in order]
            self.log(f"map: probing {[k for k, _ in targets]}")
        for cell, pos in targets:
            self.g.click(*pos)
            for _ in range(8):
                time.sleep(0.6)
                if not Q.is_quest_map(self.g.screenshot()):
                    self.pos = cell
                    self.log(f"map: moved to {cell}")
                    return
        self.log("map: no node responded")

    def start_quest(self, row: int):
        im = self.g.screenshot()
        if Q.is_quest_map(im) or P.is_battle(im):
            self.log("quest already in progress")
            return
        self.g.click(580, 51 + 16 * row)
        time.sleep(1.5)
        self.g.click(38, 88)
        self.log(f"start quest row {row}")
        time.sleep(2.5)

    def server_error(self, im=None, until: float | None = None) -> bool:
        """畫面上有遊戲的「錯誤」視窗（和伺服器斷線）：等它消失再回傳 True；沒有就回傳 False。

        遊戲會先自己重新連線（「サーバーから切断されました。再接続中です。」），連不上才變成「請重新連線」，
        要有人按。等超過 ERROR_UNLOCK_S 秒就解除輸入鎖定讓使用者處理，視窗消失後再鎖回來。
        按了之後遊戲通常會重新整理：這時連線會斷（丟出 LOST），由 cli.Runner.reconnect 等遊戲回來再接上。
        restart_after 有設（排程執行）：超過這麼久丟 Disconnected，由 cli.Runner 重開遊戲。
        until：最多等到這個時間（time.time()），到了就不等了（仍回傳 True）。
        """
        im = self.g.screenshot() if im is None else im
        if not P.find_buttons(im, "error_title", ERROR_BOX, thr=0.85):
            return False
        t0, relock = time.time(), False
        self.save("server_error", im)
        self.log("!! 遊戲和伺服器斷線（畫面出現「錯誤」視窗）：等遊戲自己重新連線")
        self.jr.write("note", what="server_error")
        while until is None or time.time() < until:
            time.sleep(1.0)
            if not P.find_buttons(self.g.screenshot(), "error_title", ERROR_BOX, thr=0.85):
                self.log(f"「錯誤」視窗已消失（{time.time() - t0:.0f} 秒），繼續")
                break
            if self.restart_after is not None and time.time() - t0 > self.restart_after:
                raise Disconnected(f"「錯誤」視窗 {time.time() - t0:.0f} 秒沒有消失")
            if self.g.locked and time.time() - t0 > ERROR_UNLOCK_S:
                self.g.lock(False)
                relock = True
                self.log("!! 已解除輸入鎖定：請在遊戲裡按「錯誤」視窗重新連線，連上並回到任務畫面後會自動繼續")
        if relock:
            self.g.lock(True)
        return True

    def _wait_gone(self, name: str, box: tuple, timeout: float, thr: float = 0.8):
        """按了結算 / 彈窗的 OK 之後：等那個按鈕從畫面消失（最多 timeout 秒，和以前固定等的時間一樣）。"""
        end = time.time() + timeout
        while time.time() < end:
            time.sleep(0.3)
            im = self.g.screenshot()
            if not P.find_buttons(im, name, box, thr=thr):
                return

    def take_bonus(self) -> bool:
        """結算的抽卡小遊戲（對戰的 Bonus 夠多時，按了結算 OK 之後出現）：領走目前的卡片，回傳有沒有按。

        不按「下一個卡片」：那是猜骰子高低，猜錯就拿不到卡片。已經猜錯的（使用者自己玩到一半）按放棄。
        領完遊戲會再顯示一次結算 OK。
        """
        if self.gs is None:
            return False
        try:
            b = self.gs.bonus_button()
        except LOST:
            raise
        except Exception:  # noqa: BLE001  場景切換中
            return False
        if not b:
            return False
        self.g.click(b["x"], b["y"])
        self.log(f"結算抽卡（第 {b.get('step')} 階）→ " + ("得到卡片" if b["kind"] == "get" else "放棄（已經猜錯）")
                 + f" {(b['x'], b['y'])}")
        self.jr.write("bonus", action=b["kind"], step=b.get("step"), dice=b.get("dice"), reward=b.get("reward"))
        return True

    def run(self, limit: float):
        t0 = time.time()
        done = None
        idle = 0
        map_seen = 0
        in_quest, gone = False, 0
        live = time.time()              # 最後一次看到對戰、任務地圖、結算或彈窗的時間
        while time.time() - t0 < limit:
            im = self.g.screenshot()
            if self.server_error(im, until=t0 + limit):
                live = time.time()
                done = None
                continue
            st = self.read(im)
            if st is None:
                idle += 1
                # 遊戲還回報任務進行中，但畫面很久都不是對戰 / 地圖 / 結算（停在任務清單）：交給上層判斷
                if time.time() - live > STALE_S:
                    self.log(f"!! {STALE_S} 秒沒有看到對戰或任務地圖，視為任務已結束")
                    self.jr.write("quest", event="end", result="stale")
                    return "stale"
                # 任務結束但沒看到 QUEST CLEAR（例如全滅、放棄）：回到任務清單且沒有進行中的任務
                qi = None
                if self.gs is not None:
                    try:
                        qi = self.gs.quest_info()
                    except LOST:
                        raise
                    except Exception:  # noqa: BLE001
                        qi = None
                if qi and qi.get("quest_id"):
                    in_quest, gone = True, 0
                elif qi and qi.get("active") and in_quest:
                    gone += 1
                    if gone >= 8:
                        self.log("任務已結束（沒有看到 QUEST CLEAR）")
                        self.jr.write("quest", event="end", result="ended")
                        return "ended"
                if idle % 10 == 1:
                    self.save("nonbattle", im)
                done = None
                oks = P.find_buttons(im, "result_ok", (560, 590, 760, 650))
                if oks:
                    live = time.time()
                    time.sleep(1.0)
                    self.g.click(*oks[0])
                    self.log(f"result screen → OK {oks[0]}")
                    self._wait_gone("result_ok", (560, 590, 760, 650), 2.0)
                elif self.take_bonus():
                    live = time.time()
                # 只按「確定認得」的彈窗：有「獲得寶箱」標題、QUEST CLEAR 或 QUEST FAILED 字樣才按 OK。
                # （其他確認視窗一律不碰；搜索任務由 cli.Runner.try_search 處理。）
                # QUEST FAILED（全滅）的視窗留在任務清單上會擋住之後的點擊（搜索、選任務），一定要按掉。
                pops = []
                failed = P.find_buttons(im, "quest_failed", (200, 290, 560, 380), thr=0.8)
                if failed or P.find_buttons(im, "treasure_title", (300, 150, 460, 230), thr=0.8) or \
                        P.find_buttons(im, "quest_clear", (200, 290, 560, 380), thr=0.8):
                    pops = P.find_buttons(im, "treasure_ok", (150, 330, 610, 520), thr=0.75)
                if pops:
                    live = time.time()
                    time.sleep(0.8)
                    self.g.click(*pops[0])
                    self.log(f"popup → OK {pops[0]}")
                    self._wait_gone("treasure_ok", (150, 330, 610, 520), 1.5, thr=0.75)
                    if failed:
                        self.log("QUEST FAILED → 結束")
                        self.jr.write("quest", event="end", result="failed")
                        return "failed"
                    if P.find_buttons(im, "quest_clear", (200, 290, 560, 380), thr=0.8):
                        self.log("QUEST CLEAR → 結束")
                        self.jr.write("quest", event="end", result="clear")
                        return "clear"
                elif not oks and Q.is_quest_map(im):
                    live = time.time()
                    map_seen = map_seen or live
                    if live - map_seen >= MAP_STABLE_S:    # 地圖穩定後才選路
                        self.walk_map(im)
                        map_seen = 0
                else:
                    map_seen = 0
                time.sleep(0.5)
                continue
            idle = 0
            live = time.time()
            key = (st["turn"], st["phase"], st["seg"])
            if st["phase"] in (None, "draw") or not st["ok"] or key == done:
                time.sleep(0.4)
                continue
            time.sleep(0.6)                 # 等發牌動畫
            st = self.read(self.shot()) or st
            if not st["ok"]:
                continue
            self.log(self.fmt(st))
            self.jr.write("state", turn=st["turn"], phase=st["phase"], seg=st["seg"], dist=st["dist"],
                          my_hp=st.get("my_hp"), foe_hp=st.get("foe_hp"), res_hp=st.get("res_hp"), gs=st.get("gs"))
            try:
                if st["phase"] == "move":
                    self.do_move(st)
                else:
                    self.do_battle(st, st["phase"])
            except LOST:
                raise                          # 和遊戲的連線斷了：交給上層重新連線
            except Exception as e:  # noqa: BLE001
                self.log(f"  !! error {type(e).__name__}: {e}")
                self.jr.write("note", what="error", error=f"{type(e).__name__}: {e}", phase=st["phase"])
                self.g.click(*OK_BTN)
            self.log("  OK")
            done = key
            time.sleep(0.5)
        self.log("time limit")
        self.jr.write("quest", event="end", result="timeout")
        return "timeout"


if __name__ == "__main__":
    # .venv/bin/python -m ulbot.ui.bot <log_dir> <秒數上限> <隊伍 id,...> [要開始的任務列(0起)]
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    bot = Bot(out, [int(x) for x in sys.argv[3].split(",")])
    import os
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))      # kill 時也走 finally 解除鎖定
    if os.environ.get("ULBOT_NOLOCK") != "1":                    # ULBOT_NOLOCK=1：不鎖定使用者輸入
        bot.g.lock(True)
    try:
        if len(sys.argv) > 4:
            bot.start_quest(int(sys.argv[4]))
        bot.run(float(sys.argv[2]))
    finally:
        bot.g.close()
