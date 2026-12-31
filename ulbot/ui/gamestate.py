"""直接從遊戲（Phaser 的 MainA 場景）讀對戰資料：角色卡 id、HP、異常狀態、手牌、桌上的牌、距離。

遊戲畫面是 Electron 裡的 iframe（playunlight.online），用 CDP 的 Runtime.evaluate 讀全域物件 `game`。
只讀不寫：不呼叫遊戲的任何函式、不送出任何訊息，操作仍然走滑鼠事件（cdp.Game）。

讀到的資料比畫面辨識精確：
- 角色：card_id（不必再用字型比對名稱）、hp / hp_max、state（[{type, turn}]）、是否在場（main）。
- 手牌：兩面的種類與數值、目前哪一面朝上（card_rotated=True → 第二面朝上）、事件卡的編號。
- 對手：桌上已翻開的牌、蓋著的牌數。
- page：手牌的頁（每頁 9 張，翻頁時整排牌左右移 540）：目前頁、總頁數、上一頁 / 下一頁按鈕（沒顯示就是 None）。
"""
from __future__ import annotations

import itertools
import json
import re
import urllib.request

import websocket

from ..engine.generated import consts as C

FACE = {"swd": "SWD", "gun": "ARW", "shi": "DEF", "mov": "MOVE", "spe": "SPC"}

# 遊戲的狀態名稱 → 引擎的 (狀態編號, 強度由誰決定)
#   "n" = 名稱後面的數字是強度（atkB3 → 攻擊 +3），回合數另計
#   整數 = 固定強度；回合欄位就是剩餘回合，或（不會自然解除的）累積層數
STATE_MAP = {
    "poison": (C.STATE_POISON, 1), "poison2": (C.STATE_POISON2, 1), "mahi": (C.STATE_PARALYSIS, 1),
    "atkB": (C.STATE_ATK_UP, "n"), "atkD": (C.STATE_ATK_DOWN, "n"),
    "defB": (C.STATE_DEF_UP, "n"), "defD": (C.STATE_DEF_DOWN, "n"),
    "movB": (C.STATE_MOVE_UP, "n"), "movD": (C.STATE_MOVE_DOWN, "n"),
    "bers": (C.STATE_BERSERK, 1), "stun": (C.STATE_STOP, 1), "huin": (C.STATE_SEAL, 1),
    "jikai": (C.STATE_DEAD_COUNT, 1), "immo": (C.STATE_UNDEAD, 1), "scare": (C.STATE_STONE, 1),
    "rege": (C.STATE_REGENE, 1), "bind": (C.STATE_BIND, 1), "chaos": (C.STATE_CHAOS, 1),
    "stigma": (C.STATE_STIGMATA, 1), "dbuff": (C.STATE_STATE_DOWN, 1),
    "sticka": (C.STATE_STICK, 1), "stickd": (C.STATE_STICK, 2),
    "curse": (C.STATE_CURSE, 1), "critical": (C.STATE_BLESS, 1), "control": (C.STATE_CONTROL, 1),
    "target": (C.STATE_TARGET, 1), "dark": (C.STATE_DARK, 1),
}
# 對自己不利、值得用聖水解除的狀態
BAD = {"poison", "poison2", "mahi", "atkD", "defD", "movD", "stun", "huin", "jikai", "scare", "bind", "dbuff",
       "curse", "dark"}

JS = r"""(()=>{
const m=game.scene.getScene('MainA'); if(!m||!m.chara1) return 'null';
const g=o=>o&&o.frame?String(o.frame.name):null, tx=o=>o&&o.text!==undefined?Number(o.text):null;
const card=c=>{const i=c.card_image||{};return {x:Math.round(c.x),y:Math.round(c.y),t:c.card_type,s:c.card_state,r:!!c.card_rotated,
  base:g(i.card_base),a:g(i.card_base_alpha),av:tx(i.card_value_alpha),b:g(i.card_base_beta),bv:tx(i.card_value_beta)}};
const ch=(c,i,pre)=>c&&c.card_id!=null?{x:(m[pre+(i+1)]||{}).x,id:c.card_id,hp:c.hp,hp_max:c.hp_max,main:!!c.main,atk:c.atk,def:c.def,known:c.known,
  state:(c.state||[]).map(s=>({type:s.type,turn:s.turn})),
  weapon:c.weapon?{atk:(c.weapon.atk||[]).map(w=>[w.distance,w.value]),def:(c.weapon.def||[]).map(w=>[w.distance,w.value])}:null}:null;
const act=k=>game.scene.isActive(k);
const arrow=o=>o&&o.visible?{x:Math.round(o.x+(0.5-o.originX)*o.displayWidth),y:Math.round(o.y+(0.5-o.originY)*o.displayHeight)}:null;
const traps=(()=>{const out=[];const live=o=>o&&o.scene;const bk=game.scene.getScene('BackA')||{};  /* 陷阱畫在 BackA 場景 */
  const img=(o,on,kind,sign)=>{if(!live(o))return;const f=o.frame?String(o.frame.name):'';const t=Number(f.split('_').pop());
    out.push({on,kind,dist:Math.round(sign>0?(o.x-472)/104:(288-o.x)/104)+1,turn:isNaN(t)?null:t,effects:[]})};
  img(bk.cc052_sk01,'foe',276,1);img(bk.cc052_sk02,'foe',278,1);img(bk.cc052_sk03,'foe',277,1);
  img(bk.cc052_sk04,'me',279,-1);img(bk._cc052_sk04,'foe',279,1);
  const bomb=(o,on,sign)=>{if(!live(o))return;const ef=[];
    for(const r of (o.trap_effect||[])){const c=r.fillColor;if(r.width>=9)ef.push({id:({0xff0000:1,0x00ff33:2,0x00ccff:3})[c]||0,ext:0});else if(ef.length)ef[ef.length-1].ext=1}
    out.push({on,kind:395,dist:Math.round(sign>0?(o.x-472)/104:(288-o.x)/104)+1,turn:Number(o.trap_turn&&o.trap_turn.text),effects:ef})};
  bomb(bk.cc070_sk01_player,'foe',1);bomb(bk.cc070_sk01_opponent,'me',-1);return out})();
return JSON.stringify({traps,page:{now:m.card_page_now,max:m.card_page_max,sliding:!!m.card_page_sliding,prev:arrow(m.card_page_prev),next:arrow(m.card_page_next)},turn:(m.turn_text&&Number(m.turn_text.text))||m.turn,dist:(()=>{const b=game.scene.getScene('BackA');const t=b&&b.distance_text&&b.distance_text.frame?String(b.distance_text.frame.name):'';return ({short:1,middle:2,long:3})[t]||(typeof m.distance==='number'?m.distance+1:null)})(),initiative:m.initiative===undefined?null:m.initiative,
  phase:act('MovePhaseA')?'move':act('AttackPhaseA')?'attack':act('DefensePhaseA')?'defense':act('ChangePhaseA')?'change':act('DrawPhaseA')?'draw':null,
  pts:(()=>{const a=game.scene.getScene('AttackPhaseA'),d=game.scene.getScene('DefensePhaseA');const n=o=>o&&o.text!==undefined?Number(o.text):null;
    if(act('AttackPhaseA'))return {me:n(a.player_attack),foe:n(a.opponent_defense)};
    if(act('DefensePhaseA'))return {me:n(d.player_defense),foe:n(d.opponent_attack)};return null})(),
  me:[m.chara1,m.chara2,m.chara3].map((c,i)=>ch(c,i,'player_chara_card_')), foe:[m._chara1,m._chara2,m._chara3].map((c,i)=>ch(c,i,'opponent_chara_card_')),
  mine:(m.player_card||[]).filter(c=>c).map(card), theirs:(m.opponent_card||[]).filter(c=>c).map(card)})})()"""

# 結算的抽卡小遊戲（Bonus 場景）：現在可以按的「得到卡片」（get）或猜錯之後的「放棄」（quit）鈕
BONUS_JS = r"""(()=>{
const b=game.scene.getScene('Bonus');
if(!b||!game.scene.isActive('Bonus')||!b.input||!b.input.enabled||(b.item_zone&&b.item_zone.scene)) return 'null';
const d=b.bonus_data||{}, w=(b.bonus_rewards||[]).find(r=>r.reward_step===d.step)||null;
for(const kind of ['get','quit']){const o=b['btn_'+kind];
  if(o&&o.scene&&o.visible&&o.alpha>=1&&o.input&&o.input.enabled)
    return JSON.stringify({kind,x:Math.round(o.x+(0.5-o.originX)*o.displayWidth),y:Math.round(o.y+(0.5-o.originY)*o.displayHeight),
      step:d.step,dice:d.dice_current,reward:w&&{type:w.reward_type,id:w.reward_id,amount:w.reward_amount}})}
return 'null'})()"""

EVENTS_JS = "JSON.stringify(game.cache.json.get('EventCards'))"


class GameState:
    def __init__(self, port: int = 9222):
        self.port = port
        self._ids = itertools.count(1)
        self._events = None
        self.connect()

    def connect(self):
        """連上遊戲畫面的 iframe（遊戲重新整理後要重連）。"""
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list", timeout=3))
        t = next(t for t in targets if t["type"] == "iframe" and "playunlight.online" in t["url"])
        old, self.ws = getattr(self, "ws", None), websocket.create_connection(
            t["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
        if old is not None:
            try:
                old.close()
            except Exception:  # noqa: BLE001
                pass

    def _eval(self, expr: str):
        i = next(self._ids)
        self.ws.send(json.dumps({"id": i, "method": "Runtime.evaluate",
                                 "params": {"expression": expr, "returnByValue": True}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == i:
                return msg.get("result", {}).get("result", {}).get("value")

    def events(self) -> dict:
        if self._events is None:
            v = self._eval(EVENTS_JS)
            self._events = {e["id"]: e for e in json.loads(v)} if v else {}
        return self._events

    def _event_card(self, eid: int) -> dict:
        e = self.events().get(eid)
        if not e:
            return {"up": ("EVT", 0), "down": None, "event": f"EVT?{eid}"}
        f1 = [(FACE[k], e[k + "1"]) for k in FACE if e.get(k + "1")]
        f2 = [(FACE[k], e[k + "2"]) for k in FACE if e.get(k + "2")]
        if f1:
            up = f1[0]
            down = f2[0] if f2 and f2[0] != up else None
            label = {"SWD": "ATK+", "ARW": "ATK+", "DEF": "DEF+", "MOVE": "MOV+", "SPC": "SPC+"}[up[0]]
            return {"up": up, "down": down, "event": label}
        if e.get("draw"):
            return {"up": ("DRAW", e["draw"]), "down": None, "event": "DRAW", "cure": bool(e.get("holy"))}
        if e.get("heal"):
            return {"up": ("HEAL", e["heal"]), "down": None, "event": "HEAL"}
        if e.get("holy"):
            return {"up": ("CURE", 0), "down": None, "event": "CURE"}
        if e.get("break"):
            return {"up": ("BREAK", e["break"]), "down": None, "event": "BREAK"}
        return {"up": ("EVT", 0), "down": None, "event": f"EVT?{eid}"}

    def _card(self, c: dict) -> dict | None:
        if c["t"] == "action" and c["a"] in FACE and c["b"] in FACE:
            a, b = (FACE[c["a"]], int(c["av"] or 0)), (FACE[c["b"]], int(c["bv"] or 0))
            up, down = (b, a) if c["r"] else (a, b)
            out = {"up": up, "down": down, "event": None}
        elif c["t"] == "event":
            m = re.match(r"event_(\d+)", c["base"] or "")
            out = self._event_card(int(m.group(1))) if m else {"up": ("EVT", 0), "down": None, "event": "EVT?"}
            if out["down"] is not None and c["r"]:
                out["up"], out["down"] = out["down"], out["up"]
            out["event_id"] = int(m.group(1)) if m else None
        else:
            return None
        out["x"] = c["x"] - 27          # 與 perception 相同：牌的左緣
        out["y"] = c["y"]
        return out

    def read(self) -> dict | None:
        v = self._eval(JS)
        if not v or v == "null":
            return None
        r = json.loads(v)
        hand, table = [], []
        for c in r["mine"]:
            k = self._card(c)
            if k is None:
                continue
            (hand if c["y"] > 440 else table).append(k)
        hand.sort(key=lambda k: k["x"])
        for i, k in enumerate(hand):
            k["slot"] = i
        foe_table = [k for k in (self._card(c) for c in r["theirs"] if 60 < c["y"] < 300) if k]
        foe_backs = sum(1 for c in r["theirs"] if c["t"] == "back" and 60 < c["y"] < 300)
        r.update(hand=hand, my_table=sorted(table, key=lambda k: k["x"]),
                 foe_table=sorted(foe_table, key=lambda k: k["x"]), foe_backs=foe_backs,
                 foe_hand_n=sum(1 for c in r["theirs"] if c["y"] <= 60))
        return r

    def quest_info(self) -> dict | None:
        """任務地圖的狀態：{quest_id, land, cleared, active}（Quest 場景）。"""
        v = self._eval("(()=>{const q=game.scene.getScene('Quest');if(!q||!q.quest)return 'null';"
                       "return JSON.stringify({active:game.scene.isActive('Quest'),quest_id:q.quest.current_quest_id,"
                       "land:q.quest.current_land_id,from:q.quest.from_id,cleared:q.quest_cleared||[],"
                       "hp:[q.quest.chara1_hp,q.quest.chara2_hp,q.quest.chara3_hp]})})()")
        return json.loads(v) if v and v != "null" else None

    def bonus_button(self) -> dict | None:
        """結算的抽卡小遊戲要按的鈕：{kind: get / quit, x, y, step, dice, reward}；不在小遊戲或動畫中是 None。"""
        v = self._eval(BONUS_JS)
        return json.loads(v) if v and v != "null" else None

    def close(self):
        self.ws.close()


def engine_states(states: list[dict]) -> list[tuple[int, int, int]]:
    """遊戲的 state 清單 → [(引擎狀態編號, 強度, 回合/層數)]。"""
    out = []
    for s in states or []:
        m = re.match(r"([a-zA-Z]+?)(\d*)$", s.get("type") or "")
        if not m:
            continue
        name, num = m.group(1), m.group(2)
        key = name + num if (name + num) in STATE_MAP else name
        if key not in STATE_MAP:
            continue
        idx, power = STATE_MAP[key]
        power = int(num or 1) if power == "n" else power
        turn = s.get("turn") or 0
        turn = int(turn) if 0 < turn < 10 else 3        # 大於 9 的是時間戳（團體戰的計時狀態）
        out.append((idx, power, turn))
    return out


def has_bad(states: list[dict]) -> bool:
    for s in states or []:
        m = re.match(r"([a-zA-Z]+?)(\d*)$", s.get("type") or "")
        if m and (m.group(1) + m.group(2) in BAD or m.group(1) in BAD):
            return True
    return False


def current(charas: list[dict | None]) -> dict | None:
    live = [c for c in charas if c]
    return next((c for c in live if c["main"]), live[0] if live else None)


def overlay(st: dict, gs: dict) -> dict:
    """把遊戲資料蓋到 perception.read_state 的結果上（階段與 OK 鈕仍以畫面為準）。"""
    me, foe = current(gs["me"]), current(gs["foe"])
    st = dict(st)
    st["gs"] = gs
    st["hand"] = gs["hand"]
    st["my_cards"] = gs["my_table"]
    st["foe_cards"] = gs["foe_table"]
    if gs.get("turn"):
        st["turn"] = gs["turn"]
    if gs.get("dist") in (1, 2, 3):
        st["dist"] = gs["dist"]
    if me:
        st["my_hp"], st["my_max"] = me["hp"], me["hp_max"]
    if foe:
        st["foe_hp"], st["foe_max"] = foe["hp"], foe["hp_max"]
    st["res_hp"] = [c["hp"] for c in gs["me"] if c and c is not me]
    return st


def weapon_bonus(weapon: dict | None) -> dict:
    """遊戲的武器資料 → 引擎的加成。distance：0 = 近距離（劍）、1 = 遠距離（槍，中 / 遠）、2 = 全距離。"""
    out = {"sword_ap": 0, "arrow_ap": 0, "sword_dp": 0, "arrow_dp": 0}
    for key, suffix in (("atk", "ap"), ("def", "dp")):
        for dist, value in (weapon or {}).get(key) or []:
            if dist in (0, 2):
                out["sword_" + suffix] += value
            if dist in (1, 2):
                out["arrow_" + suffix] += value
    return out if any(out.values()) else {}
