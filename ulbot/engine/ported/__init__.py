"""翻譯好的 CharaCardEvent 方法（每批一個檔案 bNN.py）。

載入時逐一 import；某個批次檔有錯誤時只記錄下來，不影響其他批次（多個代理同時開發時用）。
"""
import importlib
import pkgutil

LOAD_ERRORS: dict[str, str] = {}

for _m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
    if _m.name.startswith(("b", "ext_")):
        try:
            importlib.import_module(f"{__name__}.{_m.name}")
        except Exception as _e:  # noqa: BLE001
            LOAD_ERRORS[_m.name] = f"{type(_e).__name__}: {_e}"
