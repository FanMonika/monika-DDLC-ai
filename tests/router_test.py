from test_ai import Brain,Provider,requests,r,response
import test_ai
from requests import exceptions as rex
from unittest.mock import Mock
test_ai.rex=rex
def make(models=()):
    p=Provider("OpenRouter","https://openrouter.ai/api/v1",models=list(models),tail=["openrouter/free"],reasoning_off=True)
    return p,Brain([p])
def fail(b,needle):
    try:b.chat([])
    except RuntimeError as err:
        assert needle in str(err) and 'PRIVATE' not in str(err),str(err)
        return str(err)
    raise AssertionError('expected failure')
def error(status,text):
    r.status_code=status
    r.json.return_value={"error":{"code":status,"message":text}}
def recover(p,b):
    assert not p.dead and "openrouter/free" in p.get_models()
    response(content="ok")
    assert b.chat([])["content"]=="ok"
p,b=make(["a","b"])
error(403,"Access denied by security policy. PRIVATE")
print(fail(b,"политикой"))
assert p.get_models()==["a","b","openrouter/free"]
recover(p,b)
p,b=make()
r.status_code=403
r.json.side_effect=ValueError()
r.text="<html>PRIVATE</html>"
fail(b,"403")
r.json.side_effect=None
recover(p,b)
r.status_code=200
r.json.return_value={"choices":[{"error":{"code":"403","message":"region PRIVATE"}}]}
fail(b,"регионе")
recover(p,b)
p,b=make(["model-a"])
first=Mock(status_code=403)
first.json.return_value={"error":{"code":403,"message":"forbidden"}}
requests.post.side_effect=[first,r]
assert b.chat([])["content"]=="ok" and b.last[1]=="openrouter/free"
requests.post.side_effect=None
assert 'model-a' in p.get_models()
print("PASS 403 JSON, HTML, embedded, model fallback and retry")
for status,hint in [(400,'вложений'),(401,'Ключ'),(402,'баланс'),(404,'недоступна'),(408,'ожидания'),(413,'большой'),(422,'формат'),(429,'запросов'),(500,'позже'),(502,'позже'),(503,'позже')]:
    p,b=make()
    error(status,"PRIVATE")
    fail(b,hint)
    if status==429 or status>=500:
        fail(b,hint)
        p.bad_until.clear()
    recover(p,b)
p,b=make()
error(429,"daily limit PRIVATE")
fail(b,"дневной")
assert p.cooldown_len==3600
for m,hint in [(rex.SSLError,'сертификат'),(rex.ReadTimeout,'вовремя'),(rex.ConnectionError,'интернет')]:
    p,b=make()
    requests.post.side_effect=m("PRIVATE")
    fail(b,hint)
    requests.post.side_effect=None
    recover(p,b)
print("PASS HTTP status hints, cooldown, network errors")

test_ai.MAX_MODELS=8
test_ai.OR_API="https://openrouter.ai/api/v1"
def candidate(name,outputs,params):
    return {"id":name+":free","architecture":{"input_modalities":["text","image"],
            "output_modalities":outputs},"supported_parameters":params}
requests.get.return_value.json.return_value={"data":[
    candidate("audio",["text","audio"],["tools"]),
    candidate("text",["text"],["tools"]),
    candidate("no-tools",["text"],["temperature"])]}
assert test_ai.discover_openrouter(p)==["text:free"]
print("PASS free model discovery")
