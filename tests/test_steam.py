"""自動設定 Steam 啟動選項（ulbot/steam.py）：用假的 Steam 資料夾測，不碰真的設定、不關任何程式。"""
import pytest

from ulbot import cli, steam

OPT = cli.PORT_OPTION

VDF = '''"UserLocalConfigStore"
{
\t"WebStorage"
\t{
\t\t"key"\t\t"{\\"a\\":\\"}{\\\\\\"\\"}"
\t}
\t"Software"
\t{
\t\t"Valve"
\t\t{
\t\t\t"Steam"
\t\t\t{
\t\t\t\t"apps"
\t\t\t\t{
\t\t\t\t\t"440"
\t\t\t\t\t{
\t\t\t\t\t\t"LaunchOptions"\t\t"-novid"
\t\t\t\t\t}
\t\t\t\t\t"3247080"
\t\t\t\t\t{
\t\t\t\t\t\t"LastPlayed"\t\t"1796385424"
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t}
}
'''


def body_without(s, *keys):
    return [l for l in s.splitlines() if not any(k in l for k in keys)]


def test_insert_line_into_game_block():
    new, old, val = steam.set_option(VDF, OPT)
    assert old is None and val == OPT
    assert '\t\t\t\t\t\t"LaunchOptions"\t\t"--remote-debugging-port=9222"\n\t\t\t\t\t\t"LastPlayed"' in new
    assert body_without(new, "LaunchOptions") == body_without(VDF, "LaunchOptions")
    assert steam.get_option(new) == OPT
    assert steam.set_option(new, OPT)[0] == new                    # 第二次不變


def test_other_game_untouched_and_escapes_kept():
    new = steam.set_option(VDF, OPT)[0]
    assert '"LaunchOptions"\t\t"-novid"' in new                    # 別的遊戲的選項不動
    assert '"{\\"a\\":\\"}{\\\\\\"\\"}"' in new                     # 跳脫的引號、括號逐字保留


@pytest.mark.parametrize("old, want", [
    ("-novid", "-novid --remote-debugging-port=9222"),
    ("--remote-debugging-port=9333", "--remote-debugging-port=9222"),
    ("FOO=1 %command% --remote-debugging-port 9333 -x", "FOO=1 %command% -x --remote-debugging-port=9222"),
    ("", "--remote-debugging-port=9222"),
    ('-path "C:\\\\A B"', '-path "C:\\\\A B" --remote-debugging-port=9222'),
])
def test_merge_existing_value(old, want):
    s = VDF.replace('\t\t\t\t\t\t"LastPlayed"', f'\t\t\t\t\t\t"LaunchOptions"\t\t"{steam._escape(old)}"\n\t\t\t\t\t\t"LastPlayed"')
    assert steam.get_option(s) == old
    new, got_old, val = steam.set_option(s, OPT)
    assert got_old == old and val == want and steam.get_option(new) == want
    assert body_without(new, "LaunchOptions") == body_without(s, "LaunchOptions")


def test_create_game_block():
    s = VDF.replace('\t\t\t\t\t"3247080"\n\t\t\t\t\t{\n\t\t\t\t\t\t"LastPlayed"\t\t"1796385424"\n\t\t\t\t\t}\n', "")
    assert '"3247080"' not in s
    new = steam.set_option(s, OPT)[0]
    assert ('\t\t\t\t\t"3247080"\n\t\t\t\t\t{\n\t\t\t\t\t\t"LaunchOptions"\t\t"--remote-debugging-port=9222"\n'
            '\t\t\t\t\t}\n\t\t\t\t}') in new
    assert steam.get_option(new) == OPT


def test_crlf_and_case_insensitive_keys():
    s = VDF.replace('"apps"', '"Apps"').replace("\n", "\r\n")
    new = steam.set_option(s, OPT)[0]
    assert '"LaunchOptions"\t\t"--remote-debugging-port=9222"\r\n' in new and "\n" not in new.replace("\r\n", "")


@pytest.mark.parametrize("bad", ['"a"\n{\n', '"a"\n{\n}\n}\n', '"a" { "b" "c', '"UserLocalConfigStore"\n{\n}\n'])
def test_bad_or_unknown_file_raises(bad):
    with pytest.raises(steam.SteamError):
        steam.set_option(bad, OPT)


@pytest.fixture
def fake_steam(tmp_path, monkeypatch):
    r = tmp_path / "Steam"
    for acct in ("111", "1288018573"):
        d = r / "userdata" / acct / "config"
        d.mkdir(parents=True)
        (d / "localconfig.vdf").write_text(VDF, encoding="utf-8")
    (r / "config").mkdir()
    (r / "config" / "loginusers.vdf").write_text(
        '"users"\n{\n\t"76561197960265839"\n\t{\n\t\t"timestamp"\t\t"100"\n\t}\n'
        '\t"76561199248284301"\n\t{\n\t\t"MostRecent"\t\t"1"\n\t\t"timestamp"\t\t"50"\n\t}\n}\n', encoding="utf-8")
    monkeypatch.setattr(steam, "root", lambda: r)
    return r


def test_most_recent_account(fake_steam):
    assert [f.parent.parent.name for f in steam.config_files()] == ["1288018573"]
    (fake_steam / "config" / "loginusers.vdf").write_text('"users"\n{\n}\n', encoding="utf-8")
    assert len(steam.config_files()) == 2                         # 認不出來：所有帳號


def test_write_option_backs_up(fake_steam):
    f = steam.config_files()[0]
    logs = []
    assert steam.option_state() == "missing"
    assert steam.write_option(f, OPT, logs.append)
    assert steam.get_option(f.read_text(encoding="utf-8")) == OPT and steam.option_state() == "set"
    baks = list(f.parent.glob("localconfig.vdf.ulbot-*.bak"))
    assert len(baks) == 1 and baks[0].read_text(encoding="utf-8") == VDF
    assert not steam.write_option(f, OPT, logs.append)            # 已經設好：不再寫、不再備份
    assert len(list(f.parent.glob("*.bak"))) == 1


def test_setup_order(fake_steam, monkeypatch):
    seq = []
    monkeypatch.setattr(cli, "_running", lambda: None)
    monkeypatch.setattr(steam, "close_game", lambda log: seq.append("close_game"))
    monkeypatch.setattr(steam, "quit_steam", lambda log: seq.append("quit_steam"))
    monkeypatch.setattr(steam, "launch_game", lambda log: seq.append("launch"))
    real_write = steam.write_option
    monkeypatch.setattr(steam, "write_option", lambda f, o, log: seq.append("write") or real_write(f, o, log))
    monkeypatch.setattr(cli, "game_state", lambda: "ok")
    assert steam.setup(log=lambda m: None, wait_s=1)
    assert seq == ["close_game", "quit_steam", "write", "launch"]
    assert steam.option_state() == "set"


def test_setup_refuses_before_touching_anything(fake_steam, monkeypatch):
    touched = []
    for name in ("close_game", "quit_steam", "launch_game"):
        monkeypatch.setattr(steam, name, lambda log, n=name: touched.append(n))
    monkeypatch.setattr(cli, "_running", lambda: 4242)
    with pytest.raises(steam.SteamError, match="機器人正在執行"):
        steam.setup(log=lambda m: None)
    monkeypatch.setattr(cli, "_running", lambda: None)
    for f in (fake_steam / "userdata").glob("*/config/localconfig.vdf"):
        f.write_text('"a"\n{\n', encoding="utf-8")                # 看不懂的設定檔：什麼都不關
    with pytest.raises(steam.SteamError):
        steam.setup(log=lambda m: None)
    assert touched == []


def test_no_steam(monkeypatch):
    monkeypatch.setattr(steam, "root", lambda: None)
    monkeypatch.setattr(cli, "_running", lambda: None)
    assert steam.config_files() == [] and steam.option_state() == "unknown"
    with pytest.raises(steam.SteamError, match="找不到"):
        steam.setup(log=lambda m: None)
