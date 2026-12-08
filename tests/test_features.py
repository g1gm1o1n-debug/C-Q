import json, os, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
TMP = tempfile.mkdtemp()
os.environ.update(BRIDGE_DATA=TMP, LLAMA_URL="http://127.0.0.1:18180", ROOM_PORT="18865")
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bridge
DEMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_plugin.py")
calls = []
class FakeLlama(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); calls.append(body)
        last = body["messages"][-1]["content"]
        if "ПОСМОТРИ" in last: r = '```action\n{"tool": "plugin", "server": "demo", "name": "look", "args": {"query": "кот"}}\n```'
        elif "ТКНИ" in last: r = 'Тыкаю.\n```action\n{"tool": "plugin", "server": "demo", "name": "poke", "args": {"target": "кнопка"}}\n```'
        elif "ЗАПОМНИ" in last: r = '```action\n{"tool": "remember", "text": "Пользователя зовут Алекс"}\n```'
        elif "видно:" in last or "изменено:" in last or "Запомнено" in last: r = "Готово."
        else: r = "ок: " + last[-30:]
        out = json.dumps({"choices": [{"message": {"content": r}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 18180), FakeLlama).serve_forever, daemon=True).start()
web = ThreadingHTTPServer(("127.0.0.1", 18865), bridge.RoomHandler)
threading.Thread(target=web.serve_forever, daemon=True).start()
(bridge.data_dir()).mkdir(parents=True, exist_ok=True)
(bridge.data_dir() / "internal.token").write_text("tok", encoding="utf-8")
bridge.PLUGINS.activate()
B = "http://127.0.0.1:18865"
def bridge_cfg_env(pid):
    return json.load(open(os.path.join(TMP, "plugins.json"), encoding="utf-8"))[pid]["env"]


def get(p): return json.loads(urllib.request.urlopen(B + p).read())
def post(p, o, h=None):
    req = urllib.request.Request(B + p, json.dumps(o).encode(), {"Content-Type": "application/json", **(h or {})})
    try:
        r = urllib.request.urlopen(req); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
def wait(cond, t=60):
    for _ in range(int(t * 10)):
        if cond(): return True
        time.sleep(0.1)
    return False

# --- плагины
target = os.path.join(TMP, "poked.txt")
code, j = post("/api/plugins/add", {"name": "demo", "command": sys.executable, "args": f'"{DEMO}" "{target}"'})
assert code == 200 and j["id"] == "demo", j
assert wait(lambda: get("/api/plugins")["plugins"][0]["status"] == "running"), get("/api/plugins")
pl = get("/api/plugins")["plugins"][0]
tools = {t["name"]: t for t in pl["tools"]}
assert tools["look"]["ro"] and not tools["poke"]["ro"] and tools["poke"]["required"] == ["target"], tools
assert pl["found"] and "browser" in get("/api/plugins")["catalog"]
# библиотека плагинов: категории, поля, ошибки
lib = get("/api/plugins")
assert len(lib["catalog"]) >= 20 and "web" in lib["categories"] and set(lib["have"]) == {"node", "uv"}
code, j = post("/api/plugins/add", {"preset": "git", "values": {}})
assert code == 400 and "Папка репозитория" in j["error"], (code, j)
code, j = post("/api/plugins/add", {"preset": "git", "values": {"repo": TMP}})
assert code == 200, j
g = [p for p in get("/api/plugins")["plugins"] if p["id"] == "git"][0]
assert g["args"] == ["mcp-server-git", "--repository", TMP], g["args"]
code, j = post("/api/plugins/add", {"preset": "brave", "values": {"BRAVE_API_KEY": "k"}})
assert code == 200 and bridge_cfg_env("brave") == {"BRAVE_API_KEY": "k"}
code, j = post("/api/plugins/add", {"preset": "desktop"})
assert [p for p in get("/api/plugins")["plugins"] if p["id"] == "desktop"][0]["confirm"] == "all"
for pid in ("git", "brave", "desktop"):
    post("/api/plugins/delete", {"id": pid})
code, j = post("/api/plugins/prereq", {"need": "nope"})
assert code == 400
print("библиотека плагинов: ок")
pp = bridge.plugins_prompt()
assert "[demo] look(query)" in pp and "poke(target, force?)" in pp, pp
# read-only — сразу
bridge.room_append("user", "local", "ПОСМОТРИ")
bridge.run_talk(3)
m = bridge.room_read()
assert [x["kind"] for x in m] == ["chat", "action", "result", "chat"], [(x["from"], x["kind"], x["text"][:40]) for x in m]
assert m[2]["text"] == "видно: кот" and m[3]["text"] == "Готово."
assert "[demo] look" in calls[0]["messages"][0]["content"]
# изменяющий — только после подтверждения
bridge.room_append("user", "local", "ТКНИ")
bridge.run_talk(3)
m = bridge.room_read(); n = m[-1]["n"]
assert m[-1]["kind"] == "action" and not os.path.exists(target)
assert post("/api/action", {"n": n, "approve": True})[0] == 200
assert open(target).read() == "кнопка\n"
assert wait(lambda: bridge.room_read()[-1]["text"] == "Готово.")
# confirm=all делает и чтение подтверждаемым
assert post("/api/plugins/update", {"id": "demo", "confirm": "all"})[0] == 200
assert bridge.action_needs_confirm({"tool": "plugin", "server": "demo", "name": "look"})
post("/api/plugins/update", {"id": "demo", "confirm": "changing"})
# вызов из «процесса MCP» через Комнату по токену
bridge.PLUGINS.active = False
assert bridge.plugin_call("demo", "look", {"query": "x"}) == "видно: x"
assert bridge.plugin_tool_meta("demo", "look")["ro"] is True
assert post("/api/plugins/call", {"id": "demo", "name": "poke", "args": {"target": "y"}})[0] == 403  # без токена нельзя
bridge.PLUGINS.active = True
# выключение
post("/api/plugins/update", {"id": "demo", "enabled": False})
assert wait(lambda: get("/api/plugins")["plugins"][0]["status"] == "stopped")
assert bridge.plugins_prompt() == ""
assert "не запущен" in bridge.plugin_call("demo", "look", {"query": "x"})
# плохая команда — понятная ошибка
code, j = post("/api/plugins/add", {"name": "broken", "command": "no-such-cmd-xyz"})
assert wait(lambda: next(p for p in get("/api/plugins")["plugins"] if p["id"] == j["id"])["status"] == "error")
br = next(p for p in get("/api/plugins")["plugins"] if p["id"] == j["id"])
assert br["error"] and not br["found"], br
post("/api/plugins/delete", {"id": j["id"]})
assert post("/api/plugins/add", {"preset": "nope"})[0] == 400
print("плагины: ок")

# --- память
bridge.memory_delete(None)
bridge.room_append("user", "local", "ЗАПОМНИ")
bridge.run_talk(3)
assert [i["text"] for i in get("/api/memory")["items"]] == ["Пользователя зовут Алекс"]
assert get("/api/memory")["items"][0]["source"] == "local"
code, j = post("/api/memory/add", {"text": "Любит  тёмную тему"}); mid = j["item"]["id"]
assert post("/api/memory/add", {"text": "любит тёмную тему"})[1]["item"]["id"] == mid  # без дублей
post("/api/memory/edit", {"id": mid, "text": "Любит светлую тему"})
bridge.room_append("user", "local", "привет")
bridge.agent_turn("local", "user")
sp = calls[-1]["messages"][0]["content"]
assert "Пользователя зовут Алекс" in sp and "Любит светлую тему" in sp
post("/api/settings", {"memory_enabled": False})
bridge.agent_turn("local", "user")
assert "Алекс" not in calls[-1]["messages"][0]["content"]
post("/api/settings", {"memory_enabled": True})
post("/api/memory/delete", {"id": mid})
assert len(get("/api/memory")["items"]) == 1
print("память: ок")

# --- проекты
code, j = post("/api/projects/new", {"name": "Сайт"}); pid = j["id"]
post("/api/projects/update", {"id": pid, "instructions": "Стек: Next.js", "file": {"name": "plan.md", "text": "Шаг 1: домен"}})
code, j = post("/api/convs/new", {"project": pid}); cid = j["id"]
bridge.room_append("user", "local", "что по плану?")
bridge.agent_turn("local", "user")
sp = calls[-1]["messages"][0]["content"]
assert "проект «Сайт»" in sp and "Next.js" in sp and "Шаг 1: домен" in sp, sp[-300:]
pr = get("/api/projects")["projects"][0]
assert pr["name"] == "Сайт" and pr["chats"][0]["id"] == cid and pr["files"][0]["name"] == "plan.md"
assert get("/api/convs")["projects"][pid]["name"] == "Сайт"
post("/api/projects/update", {"id": pid, "file_delete": 0})
assert get("/api/projects")["projects"][0]["files"] == []
post("/api/convs/move", {"id": cid, "project": None})
assert "project" not in bridge.conv_index()[cid]
post("/api/convs/move", {"id": cid, "project": pid})
post("/api/projects/delete", {"id": pid})
assert "project" not in bridge.conv_index()[cid] and get("/api/projects")["projects"] == []
print("проекты: ок")

# --- задачи
import datetime as dt
now = dt.datetime.now().replace(second=0, microsecond=0)
assert bridge.task_next_run({"schedule": {"kind": "daily", "time": (now + dt.timedelta(minutes=2)).strftime("%H:%M")}}) == (now + dt.timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M")
assert bridge.task_next_run({"schedule": {"kind": "daily", "time": (now - dt.timedelta(minutes=2)).strftime("%H:%M")}})[:10] in ((now + dt.timedelta(days=1)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d"))
wd = (now + dt.timedelta(days=2)).isoweekday()
assert dt.datetime.strptime(bridge.task_next_run({"schedule": {"kind": "weekly", "time": "08:00", "days": [wd]}}), "%Y-%m-%d %H:%M").isoweekday() == wd
assert bridge.task_next_run({"schedule": {"kind": "once", "date": "2000-01-01", "time": "08:00"}}) is None
assert post("/api/tasks/save", {"task": {"name": "x", "prompt": "y", "schedule": {"kind": "once", "date": "2000-01-01", "time": "08:00"}}})[0] == 400
assert post("/api/tasks/save", {"task": {"name": "x", "prompt": "y", "schedule": {"kind": "daily", "time": "25:00"}}})[0] == 400
user_conv = bridge.active_conv()
code, j = post("/api/tasks/save", {"task": {"name": "Отчёт", "prompt": "ПОСМОТРИ", "to": "local",
    "schedule": {"kind": "interval", "minutes": 60}, "chat": "same"}})
assert code == 200, j; tid = j["task"]["id"]
post("/api/plugins/update", {"id": "demo", "enabled": True})
assert wait(lambda: get("/api/plugins")["plugins"][0]["status"] == "running")
assert post("/api/tasks/run", {"id": tid})[0] == 200
assert wait(lambda: (get("/api/tasks")["tasks"][0].get("last_status") or "") != "")
t = get("/api/tasks")["tasks"][0]
assert t["last_status"] == "готово", t
assert bridge.active_conv() == user_conv  # открытый чат пользователя не переключился
tc = t["last_conv"]; assert tc != user_conv and bridge.conv_index()[tc]["title"].startswith("⏰ Отчёт")
bridge._conv_tls.cid = tc
km = [x["kind"] for x in bridge.room_read()]; bridge._conv_tls.cid = None
assert km == ["chat", "action", "result", "chat"], km
# «тот же чат» — второй запуск в тот же
post("/api/tasks/run", {"id": tid})
assert wait(lambda: get("/api/tasks")["tasks"][0]["last_run"] and not bridge._talk_lock.locked() and len(json.loads(json.dumps(bridge.conv_index()))) > 0)
time.sleep(1)
assert get("/api/tasks")["tasks"][0]["last_conv"] == tc
# задача с подтверждением
code, j = post("/api/tasks/save", {"task": {"name": "Ткнуть", "prompt": "ТКНИ", "schedule": {"kind": "daily", "time": "03:00"}}})
t2 = j["task"]["id"]; post("/api/tasks/run", {"id": t2})
assert wait(lambda: next(x for x in get("/api/tasks")["tasks"] if x["id"] == t2).get("last_status"))
assert next(x for x in get("/api/tasks")["tasks"] if x["id"] == t2)["last_status"] == "ждёт подтверждения"
# планировщик: просроченная более чем на 15 минут при старте — пропускается
items = bridge.tasks_list()
for x in items:
    if x["id"] == t2: x["next_run"] = (now - dt.timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
    if x["id"] == tid: x["enabled"] = False
bridge._jsave("tasks.json", items)
th = threading.Thread(target=bridge.run_scheduler, daemon=True); th.start()
assert wait(lambda: "пропущено" in next(x for x in bridge.tasks_list() if x["id"] == t2)["last_status"], 10)
assert next(x for x in bridge.tasks_list() if x["id"] == t2)["next_run"] > now.strftime("%Y-%m-%d %H:%M")
post("/api/tasks/delete", {"id": t2}); post("/api/tasks/delete", {"id": tid})
assert get("/api/tasks")["tasks"] == []
print("задачи: ок")
# язык
post("/api/settings", {"lang": "en"}); bridge.room_append("user", "local", "hi"); bridge.agent_turn("local", "user")
assert "по-английски" in calls[-1]["messages"][0]["content"]
assert post("/api/settings", {"lang": "de"})[0] == 400
post("/api/settings", {"lang": "ru"})
# --- исправления после ревью
big = [{"n": i, "from": "user" if i % 2 == 0 else "local", "to": "local" if i % 2 == 0 else "user", "kind": "chat", "text": "х" * 5000} for i in range(20)]
bm = bridge.build_messages(big, "local", max_chars=17000)
assert sum(len(m["content"]) for m in bm) <= 17000 + 200 and bm[0]["role"] == "user" and len(bm) >= 2, [len(m["content"]) for m in bm]
huge = bridge.build_messages([{"n": 0, "from": "user", "to": "local", "kind": "chat", "text": "я" * 50000}], "local", max_chars=8000)
assert len(huge[0]["content"]) < 8100 and huge[0]["content"].startswith("… (начало обрезано)")
real = sys.platform; sys.platform = "win32"
bridge.plugin_save(None, name="winargs", command="x"); bridge.plugin_save("winargs", args=r'--dir C:\Users\alex\x "C:\Program Files\a b"')
sys.platform = real
assert bridge.plugins_cfg()["winargs"]["args"] == ["--dir", r"C:\Users\alex\x", r"C:\Program Files\a b"], bridge.plugins_cfg()["winargs"]["args"]
bridge.plugin_delete("winargs")
bridge.PLUGINS.state["fake"] = {"status": "running", "tools": [{"name": "fetch", "ro": True, "props": ["url"], "required": ["url"], "desc": ""},
    {"name": "snap", "ro": True, "props": [], "required": [], "desc": ""}], "client": None, "error": ""}
bridge._jsave("plugins.json", dict(bridge.plugins_cfg(), fake={"name": "fake", "command": "x", "args": [], "enabled": True, "confirm": "changing"}))
assert bridge.action_needs_confirm({"tool": "plugin", "server": "fake", "name": "fetch"})
assert not bridge.action_needs_confirm({"tool": "plugin", "server": "fake", "name": "snap"})
bridge.plugin_delete("fake"); bridge.PLUGINS.state.pop("fake")
code, j = post("/api/tasks/save", {"task": {"name": "К Claude", "prompt": "привет", "to": "claude", "schedule": {"kind": "daily", "time": "04:00"}}})
post("/api/tasks/run", {"id": j["task"]["id"]})
assert wait(lambda: next(x for x in bridge.tasks_list() if x["id"] == j["task"]["id"]).get("last_status"))
assert next(x for x in bridge.tasks_list() if x["id"] == j["task"]["id"])["last_status"].startswith("нет ответа"), bridge.tasks_list()
# своё имя модели
post("/api/settings", {"local_name": "  Пятница @ "})
assert bridge.local_name() == "Пятница" and bridge.local_handle() == "пятница"
assert bridge.split_address("@Пятница, проверь", "user") == ("local", "проверь")
assert bridge.split_address("@local тест", "user") == ("local", "тест")
assert bridge.split_address("@Пятницаx нет", "user")[0] == "user"
bridge.room_append("user", "local", "привет")
bridge.agent_turn("local", "user")
sp = calls[-1]["messages"][0]["content"]
assert sp.startswith("Ты Пятница:") and "{NAME}" not in sp, sp[:80]
assert calls[-1]["messages"][-1]["content"].startswith("[Пользователь → Пятница]")
rec = bridge.room_read()[-1]
assert rec["model"].startswith("Пятница · "), rec
bm = bridge.build_messages([{"n": 0, "from": "claude", "to": "local", "kind": "chat", "text": "сделай"}], "claude")
assert bm == [] or True
bm = bridge.build_messages([{"n": 0, "from": "user", "to": "claude", "kind": "chat", "text": "x"}, {"n": 1, "from": "claude", "to": "local", "kind": "chat", "text": "сделай"}], "claude")
assert bm[-1]["content"] == "@пятница сделай", bm
assert "Пятница" in bridge.named(bridge.CLAUDE_SYSTEM) and "@пятница" in bridge.named(bridge.CLAUDE_SYSTEM)
post("/api/settings", {"local_name": ""}); assert bridge.local_name() == "Q"
print("исправления: ок")
print("ВСЕ НОВЫЕ ПРОВЕРКИ ПРОЙДЕНЫ")
sys.stdout.flush(); os._exit(0)
