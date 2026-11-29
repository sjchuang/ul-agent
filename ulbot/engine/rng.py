"""共用亂數產生器：Python 引擎與原版 Ruby 引擎（oracle/rng.rb）用同一套演算法，
讓同一個 seed 產生完全相同的亂數序列，方便逐步比對。

規則（兩邊必須一致）：
- next_u()：splitmix64 → 取高 53 位 → [0, 1) 浮點數
- rand(n)：n 為正整數 → floor(u * n)；n 為 0/None → u；n 為浮點數 → u * n；n 為 range → lo + floor(u * len)
- shuffle：Fisher–Yates，從最後一個往前，j = rand(i + 1)
- sample()：rand(len)；sample(k)：先 shuffle 副本再取前 k 個
- 擲骰另外有 dice 佇列，若佇列有值，MultiDuel 的 rand(6) 會優先取用
"""
from __future__ import annotations

MASK = (1 << 64) - 1


class Rng:
    def __init__(self, seed: int = 0, dice: list[int] | None = None):
        self.state = seed & MASK
        self.dice = list(dice or [])
        self.calls = 0

    def next_u(self) -> float:
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        z ^= z >> 31
        self.calls += 1
        return (z >> 11) / float(1 << 53)

    def rand(self, n=0):
        if isinstance(n, range):
            return n.start + int(self.next_u() * len(n))
        if not n:
            return self.next_u()
        if isinstance(n, float):
            return self.next_u() * n
        return int(self.next_u() * n)

    def dice_roll(self) -> int:
        """MultiDuel#battle_result 的 rand(6)。"""
        if self.dice:
            return self.dice.pop(0)
        return self.rand(6)

    def shuffle(self, a: list) -> list:
        a = list(a)
        for i in range(len(a) - 1, 0, -1):
            j = self.rand(i + 1)
            a[i], a[j] = a[j], a[i]
        return a

    def sample(self, a: list, k: int | None = None):
        if k is None:
            return a[self.rand(len(a))] if a else None
        return self.shuffle(a)[:k]
