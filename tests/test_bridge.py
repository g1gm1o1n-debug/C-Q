"""Проверка моста на фейковых серверах llama.cpp и Anthropic API."""
import asyncio
import json
import os
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TMP = tempfile.mkdtemp()
os.environ["BRIDGE_DATA"] = TMP
os.environ["LLAMA_URL"] = "http://127.0.0.1:18080"
os.environ["CLAUDE_API_URL"] = "http://127.0.0.1:18081"
os.environ["ROOM_PORT"] = "18765"
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bridge  # noqa: E402

llama_calls, claude_calls = [], []


class FakeLlama(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'{"status":"ok"}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        llama_calls.append(body)
        last = body["messages"][-1]["content"]
        if "СТРИМ" in last:
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            parts = [{"reasoning_content": "думаю "}, {"reasoning_content": "дальше"}] + [{"content": w} for w in ["Привет", ", ", "это ", "поток", "."]]
            for d in parts:
                try:
                    self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": d}]}).encode() + b"\n\n"); self.wfile.flush()
                except OSError:
                    return
                time.sleep(0.15 if "МЕДЛЕННО" in last else 0.01)
            self.wfile.write(b"data: " + json.dumps({"choices": [], "timings": {"predicted_n": 5, "predicted_per_second": 7.25}}).encode() + b"\n\ndata: [DONE]\n\n")
            return
        if "ПОКАЖИ_ПАПКУ" in last:
            reply = "Смотрю.\n```action\n{\"tool\": \"list\", \"path\": \"" + os.environ["BRIDGE_DATA"].replace("\\","/") + "\"}\n```"
        elif "СОЗДАЙ_ФАЙЛ" in last:
            reply = "Создам файл.\n```action\n{\"tool\": \"write\", \"path\": \"" + os.environ["BRIDGE_DATA"] + "/jarvis.txt\", \"content\": \"привет\"}\n```"
        elif "КОМАНДА" in last:
            reply = "```action\n{\"tool\": \"run\", \"cmd\": \"echo from-jarvis\"}\n```"
        elif "МУСОР" in last:
            reply = "```action\n{нет json\n```"
        elif "Содержимое" in last or "Команда завершилась" in last or "Записан файл" in last or "отклонил" in last or "Ошибка в блоке" in last:
            reply = "Готово, вижу результат."
        elif "ЗАПРОС_ПОМОЩИ" in last:
            reply = "@claude помоги проверить расчёт"
        elif "ДУМАЙ" in last:
            reply = "<think>внутренние мысли</think>Ответ после раздумий"
        elif body.get("chat_template_kwargs", {}).get("enable_thinking"):
            out = json.dumps({"choices": [{"message": {"content": "думал и ответил", "reasoning_content": "ход мыслей"}}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out); return
        else:
            reply = "local-ответ на: " + last[-40:]
        out = json.dumps({"choices": [{"message": {"content": reply}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers()
        self.wfile.write(out)


class FakeClaude(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        claude_calls.append((dict(self.headers), body))
        assert body["messages"][0]["role"] == "user"
        roles = [m["role"] for m in body["messages"]]
        assert all(a != b for a, b in zip(roles, roles[1:])), roles  # роли чередуются
        if body.get("thinking"):
            assert body["max_tokens"] > body["thinking"]["budget_tokens"], body
            out = json.dumps({"content": [{"type": "thinking", "thinking": "мысли Claude"}, {"type": "text", "text": "ответ с мыслями"}]}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out); return
        text = "Claude: итог для пользователя" if "последняя реплика" in body["system"] else "@local уточни, пожалуйста"
        out = json.dumps({"content": [{"type": "text", "text": text}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers()
        self.wfile.write(out)


for port, h in ((18080, FakeLlama), (18081, FakeClaude)):
    srv = ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def reset():
    for _ in range(200):
        if not bridge._talk_lock.locked():
            break
        time.sleep(0.05)
    bridge.room_archive()
    llama_calls.clear(); claude_calls.clear()


# 1. журнал и адресация ----------------------------------------------------
assert bridge.split_address("@claude  привет", "user") == ("claude", "привет")
assert bridge.split_address("@Local: текст", "user") == ("local", "текст")
assert bridge.split_address("без адреса", "user") == ("user", "без адреса")
assert bridge.split_address("@claudeX нет", "user")[0] == "user"
reset()
bridge.room_append("user", "local", "привет")
bridge.room_append("claude", "local", "второй")
bridge.room_append("local", "claude", "ответ")
bridge.room_append("system", "user", "заметка", kind="note")
msgs = bridge.room_read()
assert [m["n"] for m in msgs] == [0, 1, 2, 3]
bm = bridge.build_messages(msgs, "local")
assert [m["role"] for m in bm] == ["user", "assistant"], bm  # склейка подряд идущих user
assert "Пользователь → Jarvis" in bm[0]["content"] and "Claude → Jarvis" in bm[0]["content"]
assert bm[1]["content"].startswith("@claude ")
assert bridge.split_address("@Jarvis привет","user")==("local","привет")
assert bridge.build_messages(msgs, "claude")[0]["role"] == "user"
try:
    bridge.room_append("hacker", "all", "x"); raise SystemExit("ожидалась ошибка")
except ValueError:
    pass
print("1 журнал/адресация: ок")

# 2. ход локальной модели --------------------------------------------------
reset()
bridge.room_append("claude", "local", "ДУМАЙ про задачу")
rec = bridge.agent_turn("local", default_to="claude")
assert rec["text"] == "Ответ после раздумий" and rec["to"] == "claude" and rec["thinking"] == "внутренние мысли", rec
assert llama_calls[-1]["messages"][0]["role"] == "system"
assert llama_calls[-1]["temperature"] == 0.7 and llama_calls[-1]["stream"] is True
bridge.room_append("claude", "local", "ЗАПРОС_ПОМОЩИ", kind="task")
rec = bridge.agent_turn("local", default_to="claude")
assert rec["to"] == "claude" and rec["kind"] == "result" and rec["text"] == "помоги проверить расчёт", rec
assert "поручение" in llama_calls[-1]["messages"][0]["content"]
print("2 ход Local/think/kind: ок")

# 3. автообсуждение без ключа Claude -----------------------------------------
reset()
bridge.room_append("user", "all", "Обсудите план")
bridge.run_talk(4)
m = bridge.room_read()
assert [x["from"] for x in m] == ["user", "local"], m  # дальше очередь Claude, ключа нет
assert m[-1]["to"] == "all"
print("3 без ключа останавливается на Claude: ок")

# 4. автообсуждение с ключом ------------------------------------------------
os.environ["ANTHROPIC_API_KEY"] = "sk-test"
reset()
bridge.room_append("user", "all", "Обсудите план")
bridge.run_talk(4)
m = bridge.room_read()
assert [x["from"] for x in m] == ["user", "local", "claude", "local", "claude"], [x["from"] for x in m]
assert m[-1]["to"] == "user" and m[-1]["text"] == "Claude: итог для пользователя", m[-1]
assert {k.lower(): v for k, v in claude_calls[0][0].items()}.get("x-api-key") == "sk-test"
assert claude_calls[0][1]["model"] == "claude-sonnet-5-5"
# реплика Local с @claude при адресации к Local сама продолжает цепочку
reset(); claude_calls.clear()
bridge.room_append("user", "local", "ЗАПРОС_ПОМОЩИ")
bridge.run_talk(3)
m = bridge.room_read()
assert [x["from"] for x in m] == ["user", "local", "claude", "local"], [x["from"] for x in m]
assert m[1]["to"] == "claude" and m[2]["to"] == "local" and m[3]["to"] == "claude"
# прямой вопрос Claude без обсуждения: подсказка про итог не добавляется
reset(); claude_calls.clear()
bridge.room_append("user", "claude", "вопрос")
bridge.run_talk(3)
assert "последняя реплика" not in claude_calls[0][1]["system"]
m = bridge.room_read()
assert [x["from"] for x in m] == ["user", "claude", "local", "claude"], [x["from"] for x in m]
assert m[1]["to"] == "local" and m[-1]["to"] == "user"  # на последней реплике Claude подводит итог пользователю
assert "последняя реплика" in claude_calls[-1][1]["system"]
print("4 обсуждение с ключом: ок")

# 5. ошибки ------------------------------------------------------------------
reset()
bridge.room_append("user", "local", "привет")
os.environ["LLAMA_URL"] = "http://127.0.0.1:19999"
bridge.run_talk(2)
m = bridge.room_read()
assert m[-1]["from"] == "system" and "Нет связи" in m[-1]["text"], m[-1]
assert not bridge.talk_state()["busy"]
os.environ["LLAMA_URL"] = "http://127.0.0.1:18080"
print("5 ошибка связи -> заметка в комнате: ок")

# 6. MCP-инструменты ------------------------------------------------------------
async def mcp_test():
    reset()
    m = bridge.build_mcp()
    names = sorted(t.name for t in await m.list_tools())
    assert names == ["ask_local", "delegate_task", "inbox", "local_status", "recall", "remember", "room_history", "room_post"], names
    r = await m.call_tool("ask_local", {"prompt": "ДУМАЙ"})
    text = str(r)
    assert "Ответ после раздумий" in text and "может ошибаться" in text, text
    r = str(await m.call_tool("delegate_task", {"task": "сделай рутину"}))
    assert "local-ответ" in r
    r = str(await m.call_tool("inbox", {}))
    assert "Claude" in r or "Новых сообщений нет" in r
    bridge.room_append("user", "claude", "вопрос от пользователя")
    bridge.room_append("local", "all", "реплика всем")
    r = str(await m.call_tool("inbox", {}))
    assert "вопрос от пользователя" in r and "реплика всем" in r and "local-ответ" not in r, r
    r = str(await m.call_tool("inbox", {}))
    assert "Новых сообщений нет" in r, r
    r = str(await m.call_tool("room_post", {"text": "Привет из Claude", "to": "user"}))
    assert "записано" in r
    r = str(await m.call_tool("room_post", {"text": "x", "to": "claude"}))
    assert "Ошибка" in r
    r = str(await m.call_tool("room_history", {"last": 3}))
    assert "Привет из Claude" in r
    r = str(await m.call_tool("local_status", {}))
    assert "на связи" in r
    os.environ["LLAMA_URL"] = "http://127.0.0.1:19999"
    r = str(await m.call_tool("ask_local", {"prompt": "x"}))
    assert "Ошибка" in r, r
    os.environ["LLAMA_URL"] = "http://127.0.0.1:18080"

asyncio.run(mcp_test())
print("6 MCP-инструменты: ок")

# 7. веб-эндпоинты -----------------------------------------------------------------
reset()
web = ThreadingHTTPServer(("127.0.0.1", 18765), bridge.RoomHandler)
threading.Thread(target=web.serve_forever, daemon=True).start()
base = "http://127.0.0.1:18765"


def get(p):
    return json.loads(urllib.request.urlopen(base + p).read())


def post(p, obj, headers=None):
    req = urllib.request.Request(base + p, json.dumps(obj).encode(), {"Content-Type": "application/json", **(headers or {})})
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


html = urllib.request.urlopen(base + "/").read().decode()
assert "Комната" in html
st = get("/api/status")
assert st["local_ok"] and st["claude_api"] and not st["busy"], st
code, _ = post("/api/post", {"to": "local", "text": "Привет, Local", "rounds": 2})
assert code == 200
for _ in range(50):
    time.sleep(0.1)
    j = get("/api/messages?after=0")
    if j["total"] >= 2 and not get("/api/status")["busy"]:
        break
assert [m["from"] for m in j["messages"]] == ["user", "local"], j
assert get("/api/messages?after=1")["messages"][0]["from"] == "local"
assert post("/api/post", {"to": "local", "text": ""})[0] == 400
assert post("/api/post", {"to": "nobody", "text": "x"})[0] == 400
assert post("/api/post", {"to": "local", "text": "x"}, {"Origin": "http://evil.example"})[0] == 403
req = urllib.request.Request(base + "/api/messages", headers={"Host": "evil.example"})
try:
    urllib.request.urlopen(req); raise SystemExit("ожидался 403")
except urllib.error.HTTPError as e:
    assert e.code == 403
assert post("/api/clear", {})[0] == 200 and get("/api/messages?after=0")["total"] == 0
print("7 веб-эндпоинты и защита: ок")
# 8. настройки и размышления --------------------------------------------------------
reset()
assert get("/api/settings")["settings"]["local_thinking"] == "off"
assert post("/api/settings", {"local_thinking": "on"})[1]["settings"]["local_thinking"] == "high"
assert post("/api/settings", {"local_thinking": "maybe"})[0] == 400
assert post("/api/settings", {"claude_model": "gpt"})[0] == 400
code, j = post("/api/settings", {"local_thinking": "on", "claude_thinking": "medium", "claude_model": "claude-opus-5-5", "local_max_tokens": 999999, "local_temperature": 5})
assert code == 200 and j["settings"]["local_max_tokens"] == 32000 and j["settings"]["local_temperature"] == 2.0, j
bridge.room_append("user", "local", "вопрос")
rec = bridge.agent_turn("local", "user")
assert rec["text"] == "думал и ответил" and rec["thinking"] == "ход мыслей" and "размышления" in rec["model"], rec
assert llama_calls[-1]["max_tokens"] == 32000 and llama_calls[-1]["temperature"] == 2.0
post("/api/settings", {"local_max_tokens": 300, "local_temperature": None})
bridge.room_append("user", "local", "ещё")
bridge.agent_turn("local", "user")
assert llama_calls[-1]["max_tokens"] == 4096 and llama_calls[-1]["reasoning_effort"] == "high" and llama_calls[-1]["temperature"] == 1.0, llama_calls[-1]
bridge.room_append("user", "claude", "вопрос Claude")
rec = bridge.agent_turn("claude", "user")
assert rec["thinking"] == "мысли Claude" and rec["model"] == "Opus 5.5", rec
assert claude_calls[-1][1]["model"] == "claude-opus-5-5" and claude_calls[-1][1]["thinking"]["budget_tokens"] == 8192
assert get("/api/status")["model"] == "claude-opus-5-5"
print("8 настройки и размышления: ок")
# 9. доступ к компьютеру --------------------------------------------------------------
post("/api/settings", {"local_thinking": "off"})
reset()
bridge.room_append("user", "local", "ПОКАЖИ_ПАПКУ")
bridge.run_talk(4)
m = bridge.room_read()
assert [x["kind"] for x in m] == ["chat", "action", "result", "chat"], [(x["from"], x["kind"]) for x in m]
assert m[2]["from"] == "system" and m[2]["ref"] == 1 and "Содержимое" in m[2]["text"] and m[3]["text"] == "Готово, вижу результат."
assert get("/api/messages?after=0")["messages"][1]["status"] == "done"
reset()
target = os.path.join(TMP, "jarvis.txt")
bridge.room_append("user", "local", "СОЗДАЙ_ФАЙЛ")
bridge.run_talk(4)
m = bridge.room_read()
assert m[-1]["kind"] == "action" and not os.path.exists(target), m[-1]   # без подтверждения ничего не записано
n = m[-1]["n"]
assert get("/api/messages?after=0")["messages"][n]["status"] == "pending"
assert post("/api/action", {"n": n, "approve": True}, {"Origin": "http://evil.example"})[0] == 403
assert post("/api/action", {"n": 0, "approve": True})[0] == 400
assert post("/api/action", {"n": n, "approve": True})[0] == 200
assert open(target, encoding="utf-8").read() == "привет"
assert post("/api/action", {"n": n, "approve": True})[0] == 400   # повторно нельзя
for _ in range(50):
    time.sleep(0.1)
    if not get("/api/status")["busy"] and bridge.room_read()[-1]["from"] == "local":
        break
assert bridge.room_read()[-1]["text"] == "Готово, вижу результат."
reset()
bridge.room_append("user", "local", "КОМАНДА")
bridge.run_talk(2)
n = bridge.room_read()[-1]["n"]
assert post("/api/action", {"n": n, "approve": False})[0] == 200
m = bridge.room_read()
assert m[n + 1]["kind"] == "note" and m[n + 1]["ref"] == n and "отклонил" in m[n + 1]["text"]
assert bridge.action_status(m)[n] == "rejected"
assert "from-jarvis" in bridge.execute_action({"tool": "run", "cmd": "echo from-jarvis"})
reset()
bridge.room_append("user", "local", "МУСОР")
bridge.run_talk(3)
m = bridge.room_read()
assert any("Ошибка в блоке action" in x["text"] for x in m) and m[-1]["text"] == "Готово, вижу результат.", [x["text"] for x in m]
assert bridge.parse_action("x\n```action\n{\"tool\":\"format_c\"}\n```")[1]["tool"] == "invalid"
print("9 доступ к компьютеру: ок")

# 10. чаты, правка, удаление, перегенерация, стоп ------------------------------------------
post("/api/settings", {"local_thinking": "low"})
bridge.room_append("user", "local", "проверка уровня")
bridge.agent_turn("local", "user")
assert llama_calls[-1]["max_tokens"] == 1536 and llama_calls[-1]["reasoning_effort"] == "low"
post("/api/settings", {"local_thinking": "off"})
assert (bridge.agent_turn("local", "user") and llama_calls[-1])["reasoning_effort"] == "off"
c1 = get("/api/convs")["active"]
bridge.room_append("user", "local", "Первый чат про погоду")
code, j = post("/api/convs/new", {})
c2 = j["id"]
assert get("/api/convs")["active"] == c2 and get("/api/messages?after=0")["total"] == 0
bridge.room_append("user", "local", "второй")
titles = {c["id"]: c["title"] for c in get("/api/convs")["convs"]}
assert titles[c2] == "второй" and c1 in titles, titles
assert post("/api/convs/rename", {"id": c2, "title": "  Мой   чат "})[0] == 200
assert {c["id"]: c["title"] for c in get("/api/convs")["convs"]}[c2] == "Мой чат"
assert post("/api/convs/select", {"id": c1})[0] == 200 and get("/api/messages?after=0")["conv"] == c1
assert post("/api/convs/select", {"id": "../etc"})[0] == 400
assert post("/api/convs/delete", {"id": c2})[0] == 200 and c2 not in {c["id"] for c in get("/api/convs")["convs"]}
# правка: удаляет всё после и запускает ответ
reset()
bridge.room_append("user", "local", "старый текст")
bridge.room_append("local", "user", "ответ на старый")
bridge.room_append("user", "local", "ещё")
assert post("/api/msg/edit", {"n": 1, "text": "x"})[0] == 400  # чужое сообщение
assert post("/api/msg/edit", {"n": 0, "text": "новый текст", "rounds": 1})[0] == 200
for _ in range(50):
    time.sleep(0.1)
    if not get("/api/status")["busy"] and len(bridge.room_read()) == 2:
        break
m = bridge.room_read()
assert [x["text"] for x in m] == ["новый текст", "local-ответ на: [Пользователь → Jarvis] новый текст"], [x["text"] for x in m]
# перегенерация
assert post("/api/regenerate", {"rounds": 1})[0] == 200
for _ in range(50):
    time.sleep(0.1)
    if not get("/api/status")["busy"] and len(bridge.room_read()) == 2:
        break
assert len(bridge.room_read()) == 2 and bridge.room_read()[1]["from"] == "local"
# удаление действия вместе с его результатом, ссылки перенумеровываются
reset()
bridge.room_append("user", "local", "ПОКАЖИ_ПАПКУ")
bridge.run_talk(1)
bridge.room_append("user", "local", "КОМАНДА")
bridge.run_talk(1)
m = bridge.room_read()
assert [x["kind"] for x in m] == ["chat", "action", "result", "chat", "action"], [x["kind"] for x in m]
assert post("/api/msg/delete", {"n": 1})[0] == 200
m = bridge.room_read()
assert [x["kind"] for x in m] == ["chat", "chat", "action"] and all("ref" not in x for x in m)
assert post("/api/action", {"n": 2, "approve": False})[0] == 200 and bridge.room_read()[3]["ref"] == 2
# стоп между репликами
for _ in range(100):
    time.sleep(0.1)
    if not bridge.talk_state()["busy"]:
        break
time.sleep(0.3)
reset()
bridge.room_append("user", "all", "Обсудите")
bridge.request_stop()
t = threading.Thread(target=bridge.run_talk, args=(4,)); bridge._stop.set()
orig = bridge.agent_turn
def slow(*a, **k):
    k.pop("stoppable", None)
    r = orig(*a, **k); bridge.request_stop(); return r
bridge.agent_turn = slow
bridge.run_talk(4)
bridge.agent_turn = orig
assert len(bridge.room_read()) == 2, len(bridge.room_read())   # одна реплика, потом стоп
assert post("/api/stop", {})[0] == 200
print("10 чаты/правка/удаление/перегенерация/стоп: ок")

# 11. потоковый вывод, скорость, мгновенный стоп, инструкции ---------------------------
bridge._ok_cache["t"] = 0
reset()
seen = []
text, th, stats, stopped = bridge.call_local([{"role": "user", "content": "СТРИМ"}], on_delta=lambda a, b: seen.append((a, b)))
assert text == "Привет, это поток." and th == "думаю дальше" and not stopped, (text, th)
assert stats["tps"] == 7.2 and stats["tokens"] == 5, stats
assert any(a == "Привет," for a, b in seen) and seen[0][0] == ""
bridge.room_append("user", "local", "СТРИМ")
rec = bridge.agent_turn("local", "user")
assert rec.get("stats", {}).get("tps") == 7.2 and rec["thinking"] == "думаю дальше", rec
# партиал виден в статусе во время генерации, стоп обрывает поток
reset()
bridge.room_append("user", "local", "СТРИМ МЕДЛЕННО")
th_ = threading.Thread(target=bridge.run_talk, args=(2,)); th_.start()
part = None
for _ in range(60):
    time.sleep(0.05)
    st_ = get("/api/status")
    if st_["partial"] and st_["partial"]["text"]:
        part = st_["partial"]; break
assert part and part["who"] == "local" and part["thinking"] == "думаю дальше", part
post("/api/stop", {})
th_.join(5)
m = bridge.room_read()[-1]
assert m["from"] == "local" and "(остановлено)" in m["text"] and m["text"] != "Привет, это поток.", m
assert get("/api/status")["partial"] is None
# свои инструкции попадают в system
post("/api/settings", {"custom_instructions": "Обращайся на ты."})
bridge.room_append("user", "local", "привет")
bridge.agent_turn("local", "user")
assert "Обращайся на ты." in llama_calls[-1]["messages"][0]["content"]
post("/api/settings", {"custom_instructions": ""})
print("11 потоковый вывод/скорость/стоп/инструкции: ок")
print("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
