"""Подключение к Claude Desktop: все места конфига, чужие записи, битый файл, удаление."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bridge

home = tempfile.mkdtemp()
os.environ.update(HOME=home, USERPROFILE=home, APPDATA=os.path.join(home, "AppData", "Roaming"),
                  LOCALAPPDATA=os.path.join(home, "AppData", "Local"), LLAMA_URL="http://127.0.0.1:9090")
real = sys.platform
sys.platform = "win32"
try:
    from pathlib import Path
    Path.home = staticmethod(lambda: Path(home))
    p_roam = Path(os.environ["APPDATA"]) / "Claude" / "claude_desktop_config.json"
    p_msix = Path(os.environ["LOCALAPPDATA"]) / "Packages" / "Claude_pzs8sxrjxfjjc" / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json"
    p_data = Path(os.environ["LOCALAPPDATA"]) / "Claude-Data" / "claude_abc" / "claude_desktop_config.json"
    # 1. нет ни одного конфига — создаётся в %APPDATA%\Claude
    assert bridge.run_install() == 0 and p_roam.exists()
    e = json.loads(p_roam.read_text())["mcpServers"]["local-model"]
    assert e["command"] == sys.executable and e["args"][-1] == "mcp" and e["env"]["LLAMA_URL"] == "http://127.0.0.1:9090"
    p_roam.unlink()
    # 2. MSIX и Claude-Data с чужими данными и сломанной записью graphify — дописываем, ничего не теряем
    for p in (p_msix, p_data):
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"mcpServers": {"graphify": {}, "other": {"command": "x"}}, "preferences": {"a": 1}}), encoding="utf-8")
    paths = bridge.claude_config_paths()
    assert paths[0] in (p_msix, p_data) and paths[1] in (p_msix, p_data), paths
    assert bridge.run_install() == 0
    for p in (p_msix, p_data):
        d = json.loads(p.read_text(encoding="utf-8"))
        assert d["preferences"] == {"a": 1} and d["mcpServers"]["other"] == {"command": "x"} and "local-model" in d["mcpServers"]
        assert d["mcpServers"]["graphify"] == {}  # чужое не трогаем, только предупреждаем
        assert p.with_name(p.name + ".bak").exists()
    assert not p_roam.exists()  # раз конфиги есть, лишний не создаём
    # 3. повторная установка не дублирует
    assert bridge.run_install() == 0 and list(json.loads(p_msix.read_text())["mcpServers"]).count("local-model") == 1
    # 4. битый JSON не перезаписываем
    p_data.write_text("{ broken", encoding="utf-8")
    assert bridge.run_install() == 1 and p_data.read_text() == "{ broken"
    # 5. BOM в файле (бывает после Блокнота)
    p_data.write_text("﻿" + json.dumps({"mcpServers": {}}), encoding="utf-8")
    assert bridge.run_install() == 0 and "local-model" in json.loads(p_data.read_text(encoding="utf-8-sig"))["mcpServers"]
    # 6. удаление
    assert bridge.run_install(remove=True) == 0
    assert "local-model" not in json.loads(p_msix.read_text())["mcpServers"] and "other" in json.loads(p_msix.read_text())["mcpServers"]
finally:
    sys.platform = real
print("установка в Claude Desktop: ок")
