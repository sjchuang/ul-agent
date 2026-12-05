"""結構化的遊戲紀錄（每次執行一個 game.jsonl，一行一個事件），給之後分析與優化用。

事件種類（kind）：
  session   開始 / 結束（模式 start | record、隊伍、版本資訊）
  quest     任務開始 / 結束（quest_id、名稱、結果 clear | ended | timeout）
  search    搜索任務（地圖、進度、花費的行動力、結果 found | searching | error | none、剩下的行動力）
  map       地圖選路（位置、規劃路徑、下一步）
  state     每個決策點（或 record 模式下每次畫面變化）的完整遊戲狀態：
            回合、距離、階段、雙方角色（id、HP、狀態、武器）、手牌、桌上的牌、陷阱、畫面上的攻防合計
  decision  決策內容：移動階段各選項（移動 / 換角）的分數與選擇；戰鬥階段選的牌、技能、引擎精算結果
  action    每一次點擊（座標、呼叫的函式）
  check     出牌後畫面數字與沙盒的核對
  note      其他紀錄（收回失敗、錯誤等）
"""
from __future__ import annotations

import json
import time
from pathlib import Path


def _card(c):
    if isinstance(c, dict) and "up" in c:
        return {k: c.get(k) for k in ("up", "down", "event", "event_id") if c.get(k) is not None}
    return c


def clean(o, depth: int = 0):
    """轉成可寫進 JSON 的形式（牌只留面值；物件轉字串；限制深度）。"""
    if depth > 8:
        return str(o)
    if isinstance(o, dict):
        if "up" in o and ("down" in o or "event" in o):
            return _card(o)
        return {str(k): clean(v, depth + 1) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple, set)):
        return [clean(v, depth + 1) for v in o]
    if isinstance(o, (str, int, float, bool)) or o is None:
        return o
    return str(o)


class Journal:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.f = open(self.path, "a", encoding="utf-8")
        self.seq = 0

    def write(self, kind: str, **data):
        self.seq += 1
        rec = {"t": round(time.time(), 3), "seq": self.seq, "kind": kind, **clean(data)}
        self.f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.f.flush()

    def close(self):
        try:
            self.f.close()
        except Exception:  # noqa: BLE001
            pass


def read(path: Path) -> list[dict]:
    out = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out
