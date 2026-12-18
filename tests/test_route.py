"""任務地圖選路（ui/questdata.plan）：最多資源 / 最少打鬥，用假的地圖測。"""
import pytest

from ulbot.ui import questdata as QD

REAL_GRAPH = QD.graph


def node(monster=False, reward=None):
    return {"land": 0, "monster": monster, "treasure": bool(reward), "reward": reward, "name": ""}


# 三條直線（每欄只連到下一列的同一欄）：
#   第 0 欄：怪EXP → 怪 → 空           1 格獎勵（EXP）、打 2 場
#   第 1 欄：怪紅寶箱 → 怪綠寶箱 → 寶石  3 格獎勵、打 2 場
#   第 2 欄：空 → 綠寶箱 → 空          1 格獎勵、不用打
NODES = {(0, 0): node(True, "exp"), (1, 0): node(True), (2, 0): node(),
         (0, 1): node(True, "red"), (1, 1): node(True, "green"), (2, 1): node(False, "gem"),
         (0, 2): node(), (1, 2): node(False, "green"), (2, 2): node()}
EDGES = {(r, c): [(r + 1, c)] if r < 2 else [] for (r, c) in NODES}


@pytest.fixture(autouse=True)
def fake_map(monkeypatch):
    monkeypatch.setattr(QD, "graph", lambda quest_id: (NODES, EDGES))


def col(mode, hp=None):
    p = QD.plan(1, None, (), mode, hp_ratio=hp)
    assert len({c for _, c in p["path"]}) == 1
    return p["path"][0][1]


def test_most_resources_takes_the_most_chests():
    assert col("resources") == 1                     # 3 格勝過 1 格 EXP（以前的順序會選 EXP 那條）


def test_fewest_fights():
    assert col("fewest") == 2


def test_fewest_fights_ties_go_to_more_rewards(monkeypatch):
    nodes = {**NODES, (2, 2): node(False, "red")}                               # 不用打的那條也多一格
    nodes[(0, 0)] = node(False, "gem")
    nodes[(1, 0)] = node(False)
    monkeypatch.setattr(QD, "graph", lambda quest_id: (nodes, EDGES))
    assert col("fewest") == 2                        # 第 0、2 欄都不用打：第 2 欄 2 格 > 第 0 欄 1 格


def test_same_count_prefers_exp_then_fewer_fights(monkeypatch):
    nodes = {(0, 0): node(True, "gem"), (0, 1): node(True, "exp"), (0, 2): node(False, "gem")}
    monkeypatch.setattr(QD, "graph", lambda quest_id: (nodes, {k: [] for k in nodes}))
    assert QD.plan(1, None, (), "resources")["path"] == [(0, 1)]                        # 一樣一格：EXP 優先
    del nodes[(0, 1)]
    assert QD.plan(1, None, (), "resources")["path"] == [(0, 2)]                        # 一樣是寶石：不用打的


def test_low_hp_avoids_fights_in_resources_mode():
    assert col("resources", hp=0.4) == 1             # HP 一半以下：有獎勵的戰鬥照打
    assert col("resources", hp=0.25) == 2            # HP 30% 以下：寧可少拿也不打
    assert col("fewest", hp=0.9) == 2


def test_unknown_mode_falls_back_to_resources():
    assert QD.route_mode("oops") == "resources" and QD.route_mode(None) == "resources"
    assert col("oops") == 1


def test_real_quest_data(monkeypatch):
    monkeypatch.setattr(QD, "graph", REAL_GRAPH)
    p = QD.plan(1042, None, (), "resources")                                             # 2026-12-16 實機跑過的任務
    assert p["path"] == [(0, 0), (1, 1), (2, 2)] and p["next"] == (127, 124)            # 寶石 → EXP → 綠寶箱
    assert QD.plan(1042, None, (), "fewest")["path"]
