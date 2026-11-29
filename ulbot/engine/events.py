"""事件框架：對應原版 rule/event/event.rb。

原版語意（照抄）：
- 呼叫事件方法 X（例如 owner.damaged_event(d)）時：
  1. 依序執行 X 的 before hooks（依 priority 由小到大排序）
  2. 若有 proxy hook 就呼叫 proxy，否則呼叫本體函式
  3. 依序執行 X 的 after hooks
  4. 呼叫 finish listeners（ret 作為參數）
- 註冊 before hook：插到清單最前面再依 priority 穩定排序；after hook：加到最後再排序。
- 有 goal 的 hook（例如 goal ["self", :use_end?]）會同時在目標事件的 before 清單最前面
  插入一個 priority -1 的「移除器」；事件觸發時移除器檢查 goal，成立就把 hook 和自己移除。
- send_all_hook：逐一呼叫，若呼叫後清單長度改變，就重新複製清單並從頭開始（原版行為）。

hook 一律存成 (接收者物件, 函式名稱, priority) 的 tuple，不存 lambda，這樣 deepcopy 才能正確複製整個對局。
函式名稱透過 FUNCS 註冊表查到實際的 Python 函式：FUNCS[name](receiver)。
"""
from __future__ import annotations

from typing import Any, Callable

# 全域函式註冊表：名稱 → fn(receiver)。技能/被動/狀態的方法本體都註冊在這裡。
FUNCS: dict[str, Callable] = {}


def rb_name(meth: str) -> str:
    """Ruby 方法名 → Python：結尾 ? 改成 _q（dead? → dead_q），結尾 = 不會出現在這裡。"""
    return meth[:-1] + "_q" if meth.endswith("?") else meth


def func(name: str | None = None):
    """註冊一個 hook 函式：@func() def check_aiming_feat(ev): ..."""
    def deco(fn):
        FUNCS[name or fn.__name__] = fn
        return fn
    return deco


class Hook:
    __slots__ = ("recv", "name", "priority", "remover_of")

    def __init__(self, recv, name: str, priority: int = 0, remover_of=None):
        self.recv = recv
        self.name = name
        self.priority = priority
        self.remover_of = remover_of  # 若是移除器：(Rule, target, kind)

    def key(self):
        return (id(self.recv), self.name, self.priority)

    def __eq__(self, other):
        return isinstance(other, Hook) and self.recv is other.recv and self.name == other.name \
            and self.priority == other.priority

    def __hash__(self):
        return hash((id(self.recv), self.name, self.priority))

    def call(self):
        if self.remover_of is not None:
            rule, target, kind = self.remover_of
            rule.try_remove(self.recv, target, kind)
            return None
        fn = FUNCS.get(self.name)
        if fn is None:
            m = getattr(self.recv, self.name, None)
            if callable(m):
                return m()
            from .chara_card import _missing_stub
            return _missing_stub(self.name)()
        return fn(self.recv)


def send_all_hook(lst: list[Hook]):
    li = list(lst)
    while li:
        restarted = False
        for i, h in enumerate(li):
            h.call()
            if len(li) != len(lst):
                li = list(lst)
                restarted = True
                break
        if not restarted:
            break


class Hookable:
    """可以被掛 hook 的物件（Entrant、MultiDuel、CharaCardEvent…）。"""

    def _hk(self, event: str) -> dict:
        d = self.__dict__.setdefault("_hooks", {})
        h = d.get(event)
        if h is None:
            h = d[event] = {"before": [], "after": [], "proxy": None}
        return h

    def add_hook(self, event: str, kind: str, hook: Hook):
        h = self._hk(event)
        if kind == "proxy":
            h["proxy"] = hook
            return
        lst = h[kind]
        if hook in lst:
            return
        if kind == "before":
            lst.insert(0, hook)
        else:
            lst.append(hook)
        lst.sort(key=lambda x: x.priority)

    def remove_hook(self, event: str, kind: str, hook: Hook):
        h = self._hk(event)
        if kind == "proxy":
            if h["proxy"] == hook:
                h["proxy"] = None
            return
        try:
            h[kind].remove(hook)
        except ValueError:
            pass

    def add_finish_listener(self, event: str, fn: Callable):
        self.__dict__.setdefault("_listeners", {}).setdefault(event, []).append(fn)

    def fire(self, event: str, body: Callable, *args):
        """執行事件：before hooks → proxy/本體 → after hooks → finish listeners。"""
        hooks = self.__dict__.get("_hooks", {}).get(event)
        if hooks:
            if hooks["before"]:
                send_all_hook(hooks["before"])
            proxy = hooks["proxy"]
            ret = FUNCS[proxy.name](proxy.recv, *args) if proxy else body(*args)
            if hooks["after"]:
                send_all_hook(hooks["after"])
        else:
            ret = body(*args)
        for fn in self.__dict__.get("_listeners", {}).get(event, ()):
            fn(self, ret)
        return ret


def event(name: str, body: str):
    """在類別上宣告事件方法：damaged_event = event("damaged_event", "damaged")。"""
    def method(self, *args):
        return self.fire(name, getattr(self, body), *args)
    method.__name__ = name
    return method


# ---------------------------------------------------------------------------
# 規則（對應原版每個 EventRule 類別）
# ---------------------------------------------------------------------------
class Rule:
    """一條 hook 規則：在 obj（"owner"/"foe"/"duel"/"self"…）的 hook 事件上掛 func。"""

    def __init__(self, name: str, func: str, kind: str = "instant", obj: str | None = None,
                 hook: str | None = None, priority: int = 0, goal: list | None = None):
        self.name = name          # 規則事件名稱（例如 check_add_aiming_feat_event）
        self.func = func          # 要呼叫的函式名稱（FUNCS 的 key）
        self.kind = kind          # "before" / "after" / "proxy" / "instant"
        self.obj = obj
        self.hook = hook
        self.priority = priority
        self.goal = goal or []    # [[("self","use_end?"), ...], ...]：任一組全部成立即視為達成

    def resolve_target(self, recv) -> Any:
        if self.obj == "self":
            return recv
        return getattr(recv, self.obj)

    def register(self, recv):
        """對應呼叫 xxx_event 註冊 hook。"""
        if self.kind not in ("before", "after", "proxy"):
            return
        target = self.resolve_target(recv)
        if target is None:
            return
        target.add_hook(self.hook, self.kind, Hook(recv, self.func, self.priority))
        if self.goal:
            target.add_hook(self.hook, "before", Hook(recv, f"__remove__{self.name}", -1,
                                                      remover_of=(self, target, self.kind)))

    def goal_met(self, recv) -> bool:
        for group in self.goal:
            ok = True
            for who, meth in group:
                obj = recv if who == "self" else getattr(recv, who)
                v = getattr(obj, rb_name(meth))
                if not (v() if callable(v) else v):
                    ok = False
                    break
            if ok:
                return True
        return False

    def try_remove(self, recv, target, kind):
        if self.goal_met(recv):
            target.remove_hook(self.hook, kind, Hook(recv, self.func, self.priority))
            target.remove_hook(self.hook, "before", Hook(recv, f"__remove__{self.name}", -1))


# 規則註冊表：規則事件名稱 → Rule（由 rules_gen.py 從 chara_card_event.rb 自動產生）
RULES: dict[str, Rule] = {}
