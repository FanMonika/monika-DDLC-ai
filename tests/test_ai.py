"""Offline checks for the model adapters and chat loop without starting the Windows UI."""
import ast, re, time, json, traceback, pathlib, hashlib, os, urllib.parse
from unittest.mock import Mock
import sys
path=pathlib.Path(__file__).resolve().parents[1]/"monika.py"
sys.path.insert(0,str(path.parent))
from club_dialogue import ClubDialogue,NAMES,normalize
s=path.read_text(encoding="utf8")
compile(s,str(path),"exec")
tree=ast.parse(s)
keep=[]
for n in tree.body:
    if getattr(n,"name","") in ("ApiError","ProviderError","Provider","Brain","adapt","visible_reply","without_images","get_system","image_part","GigaChatProvider","detect_ollama","short_id","_http_client","discover_openrouter"):
        keep.append(n)
    if getattr(n,"name","")=="App":
        n.bases=[]
        n.body=[m for m in n.body if getattr(m,"name","") in ("trim_history","worker","_music_worker")]
        keep.append(n)
tree.body=keep
exec(compile(tree,"monika.py","exec"))
GIGACHAT_CA=str(path.parent/"certs"/"gigachat.pem")
TOOLS=[{"function":{"name":name}} for name in ["look_at_screen","weather"]]
SETTINGS={}
MEMORY={}
CLUB=ClubDialogue(MEMORY,SETTINGS)
is_companion=lambda:False
EMOTIONS=["happy"]
memory_prompt=lambda:""
is_yuri=is_sayori=is_natsuki=lambda:False
detect_sillytavern=lambda:None
requests=Mock()
direct=requests.Session.return_value
assert _http_client("https://openrouter.ai/api/v1") is requests
assert _http_client("http://localhost:11434") is direct and not direct.trust_env
assert _http_client("http://[::1]:11434") is direct
assert _http_client("http://127.0.0.1:8000") is direct
assert _http_client("https://localhost.example.com") is requests
direct.get=requests.get
direct.post=requests.post
print("PASS proxy routing")
os.environ.pop("OLLAMA_MODEL",None)
r=requests.post.return_value
requests.get.return_value.json.return_value={"models":[{"name":"a"}]}
r.json.return_value={"capabilities":["tools"]}
p=detect_ollama()
detect_ollama=lambda:None
b=Brain([p])
def response(status=200,**msg):
    r.status_code=status
    r.json.return_value={"choices":[{"message":msg}]} if status==200 else {"error":{"message":"context too long"}}
def body():
    return requests.post.call_args.kwargs["json"]
response(400)
try:b.chat([])
except RuntimeError:pass
else:raise AssertionError()
response(content="ok")
assert b.chat([])["content"]=="ok"
assert body()["tools"]==TOOLS[1:] and "look_at_screen" not in body()["messages"][0]["content"]
p.vision=True
b.chat([])
assert body()["tools"]==TOOLS
b.chat([],allow_tools=False)
assert "tools" not in body() and "app_control" not in body()["messages"][0]["content"]
print("PASS 400 recovery, Ollama tools, vision filtering, final-only request")
def call(i=1,args='{"city":"M"}'):
    return {"tool_calls":[{"id":str(i),"function":{"name":"weather","arguments":args}}]}
def app(*answers):
    a=App()
    a.history=[]
    a.brain=Mock()
    a.brain.chat.side_effect=answers
    a.root=Mock()
    a.say=Mock()
    a.save_history=Mock()
    a.run_tool=Mock(return_value=("sunny",None))
    return a
ok={"content":"[happy] ok"}
a=app(call(),call(2,'{ "city": "M" }'),ok)
a.worker("test",False)
assert a.run_tool.call_count==1 and a.history[-1]["content"]==ok["content"]
assert not a.brain.chat.call_args.kwargs["allow_tools"]
g=GigaChatProvider("dummy")
g.ensure_token=Mock()
g.chat(a.history)
assert requests.post.call_args.kwargs["verify"]==GIGACHAT_CA
assert requests.post.call_args.args[0]=="https://api.giga.chat/v1/chat/completions"
assert body()["model"]=="GigaChat-2"
msgs=body()["messages"]
assert "sunny" in msgs[1]["content"] and "weather" in msgs[1]["content"]
assert "app_control" not in msgs[0]["content"] and "remember" not in msgs[0]["content"]
assert not any("tool_calls" in m or m["role"]=="tool" for m in msgs)
print("PASS duplicate prevention, textual tool results, GigaChat prompt")
a=app(*[call(i,json.dumps({"city":i})) for i in range(6)])
a.worker("test",False)
assert a.run_tool.call_count==5 and a.history[-1]["role"]=="assistant" and "Остановила" in a.history[-1]["content"]
a=app({"tool_calls":[call(i,json.dumps({"city":i}))["tool_calls"][0] for i in range(7)]},ok)
a.worker("test",False)
assert a.run_tool.call_count==5 and a.history[-1]["content"]==ok["content"]
a=app(call(1,"{"),ok)
a.worker("test",False)
assert not a.run_tool.called
print("PASS loop limit, batch limit, malformed arguments")
grab_screen=lambda:"DATA_TEST"
a=app(ok,ok,ok)
inputs=[]
def record(messages,**kwargs):
    inputs.append(repr(messages))
    return ok
a.brain.chat.side_effect=record
a.worker("screen",True)
a.worker("hello",False)
a.history.append({"role":"user","content":[image_part("DATA_TEST")]})
a._music_worker("x","y","song")
assert ["DATA_TEST" in m for m in inputs]==[True,False,False]
assert visible_reply("<think>private</think>hello")=="hello"
assert visible_reply("ok<THINK>private")=="ok"
a=app({"content":"<think>private"})
a.worker("test",False)
assert "private" not in str(a.history) and "полный ответ" in a.history[-1]["content"]
print("PASS screen removal, music context, complete and truncated think blocks")
