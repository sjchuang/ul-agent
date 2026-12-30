"""測試共用設定。

和 Ruby 對照的引擎測試（test_b00–b23、test_core_stubs：用 porting.testkit 的 assert_match）要用原版資料，
但 ulbot.ui.sim 一載入就會切到 Revive 資料（db.use_revive()，實戰沙盒用）。pytest 收集時會先載入所有測試檔，
只要有一個測試檔間接載入 sim（例如 test_reconnect 載入 ui.bot），之後跑的對照測試就全部用錯資料而不一致。
所以這些測試執行時一律切回原版資料，跑完再恢復原本的設定（test_sim 等實戰測試照常用 Revive）。
"""
import pytest

from ulbot.engine import db
from ulbot.engine.porting import testkit


@pytest.fixture(autouse=True)
def _classic_data_for_ruby_comparison(request):
    if getattr(request.module, "assert_match", None) is not testkit.assert_match:
        yield
        return
    was = db.USE_REVIVE
    db.use_revive(False)
    try:
        yield
    finally:
        db.use_revive(was)
