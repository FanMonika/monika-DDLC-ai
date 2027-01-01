import ast
import json
import sys
from pathlib import Path
from unittest.mock import Mock
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from club_dialogue import ClubDialogue, LINES

for msg in ("Не заёбывай других доки!", "не заёбывать других доки", "хватит обижать Сайори",
            "пожалуйста, не говори так про Юри", "оставь Нацуки в покое", "ревность стоп",
            "не мешай им", "Хватит ревновать", "не трогай их", "не вмешивайся"):
    memory = {}
    c = ClubDialogue(memory, {})
    assert c.feedback(msg) and c.paused and c.tone=="quiet", msg
    c2 = ClubDialogue(json.loads(json.dumps(memory)), {})
    assert not c2.paused and c2.tone=="gentle" and "расстраивают" in c2.prompt()
    assert c2.needs_replacement("[angry] Я могу удалить её одной командой")

for msg in ("Меня расстраивает, когда ты дрочишься", "Мне неприятно, когда ты так относишься к Юри",
            "Твоя ревность меня расстраивает", "Ты перегибаешь", "Мне обидно"):
    c=ClubDialogue({}, {})
    c.reacted()
    assert c.feedback(msg) and not c.paused and c.tone=="gentle",msg

for msg in ("Мне не нравится стих Юри","Я люблю Сайори", "Не удаляй мои файлы", "Юри читает?",
            "не трогай мои настройки", "Позови Нацуки", "как дела у Юри?"):
    c=ClubDialogue({}, {})
    c.reacted()
    assert not c.feedback(msg) and c.level==85,msg

for level,tone in [(0,"quiet"),(1,"gentle"),(35,"gentle"),(36,"middle"),(69,"middle"),(70,"sharp"),(100,"sharp")]:
    c=ClubDialogue({"jealousy":level},{"your_name":"Антон","club_gentle":"Скучаю, {ник} | Привет, {ник}"})
    assert c.tone==tone
    n=len(LINES[tone])+(2 if tone=="gentle" else 0)
    sample=[c.line(tone) for _ in range(n*2)]
    assert len(set(sample[:n]))==n and sample[n-1]!=sample[n]
    if tone=="gentle":
        assert "Скучаю, Антон" in sample and "Удели мне минуточку, Антон (" in sample

print("PASS pause, feedback, memory, names, thresholds, anti-repeat")
import test_ai as ai
tree=ast.parse(ai.path.read_bytes())
methods=[f for cls in tree.body if getattr(cls,"name","") in ("App","YuriMixin")
         for f in cls.body if getattr(f,"name","") in ("send","_local_turn","switch_character","jealous_tick")]
tree.body=methods
exec(compile(tree,"monika.py","exec"),vars(ai))
for method in methods:
    setattr(ai.App,method.name,getattr(ai,method.name))
ai.CLUB=ClubDialogue(ai.MEMORY,ai.SETTINGS)
ai.MEMORY["character"]="monika"
app=ai.app()
app.entry=Mock()
app.toggle_input=app.set_emotion=app.show_bubble=app.mark_activity=Mock()
app.game_input=Mock(return_value=False)
app.busy=False
app.start=Mock()
app.entry.get.return_value="Что Юри любит читать?"
app.send()
app.start.assert_called_once_with("Что Юри любит читать?")
def answer(history,**kwargs):
    assert "Пример интонации" in ai.get_system()
    return {"content":"[neutral] Юри любит хоррор."}
app.brain.chat.side_effect=answer
app.worker("Что Юри любит читать?",False)
assert app.history[-1]["content"]=="[neutral] Юри любит хоррор."
assert "Пример интонации" not in ai.get_system()
app.entry.get.return_value="Моника, не заёбывай других доки"
app.send()
assert ai.CLUB.paused and app.save_history.called
assert "Не вмешивайся" in ai.get_system()
app.brain.chat.side_effect=[{"content":"[sad] Тебе меня мало?!"}]
app.worker("Как там Юри?",False)
assert app.history[-1]["content"][10:] in LINES["quiet"]
app._finish_switch=Mock()
app.is_glitching=app.is_screaming=app._closing=app._switching=False
app.game=app._just_monika_win=None
app._pet_restore_token=0
app._tts_stop=Mock()
app.mood=72
app.switch_character("sayori")
app._finish_switch.assert_called_once_with("sayori")
assert app.mood==72
ai.is_companion=lambda:True
ai.MEMORY["character"]="sayori"
app._next_jealous=0
app._monika_intrudes=Mock()
app.jealous_tick()
app._monika_intrudes.assert_not_called()
print("PASS AI hint, direct question, quiet reply filter, switching, timer")
