"""Batch 4 補丁（以 hasattr 保護）。

CharaCardEvent.__getattr__ 把名稱以 check_ 開頭的未設定屬性當成「未翻譯方法」，回傳一個（真值的）stub。
原版的 @check_feat_range_free 是實例變數（chara_card.rb 19709-19715，初始為 nil），
因此 CharaCardEvent.check_feat 讀到 stub 會誤判為「無視距離」，使 L:/M:/S: 距離條件失效
（例：深淵 53 在中距離防禦時誤發動砂漠の蜃気楼 L:）。
這裡給類別一個預設值 None（= Ruby nil），實例賦值後照常覆蓋。
"""
from ..chara_card import CharaCardEvent

if not hasattr(CharaCardEvent, "check_feat_range_free"):
    CharaCardEvent.check_feat_range_free = None
