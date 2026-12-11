"""Server par bharne wali "khali parchi": engine prompt nahi bhejta, sirf haqaiq.

KYUN
Stonic ke prompts (kirdar, awaaz ke qaide, kaam ka tareeqa, yaadash ki adaat) is
PC par na hon, taake app ki files kholne wale ko khali dhancha mile. Engine model
ko ye bhejta hai:

    @@STONIC:1:<nuskha>:<base64url(JSON haqaiq)>@@

aur Stonic ka gateway (stonic-cloud-gateway/src/prompts/) us ki jagah asal matn
rakhta hai — HAMESHA, dono raaston par: Stonic Cloud, aur apni keys (mode = custom,
config.Gateway — request user ki key ke saath gateway se provider tak jati hai).
Engine ke paas purana poora matn hai hi nahi (wo sirf jaanch ke liye `prompt_master/`
mein hai, installer mein nahi). Haqaiq mein sirf wo cheezein hain jo is PC / is user
ki hain: kirdar ka naam, zubaan, kaun se tools mile, PC ke folder, pichli baat.

Parchi do qism ki:
    system / tools     voice.agent, voice.work, voice.talk, voice.tool, voice.mouth
    user ka paigham    voice.open (raasta khulne ka ishara), voice.cue (har jumle ke
                       saath ke note: "moment", kaam ruka, khamoshi ka moqa …) —
                       gateway inhein tab hi bharta hai jab POORA user paigham (ya
                       us ka ek poora text tukra) sirf yehi ek parchi ho.

QAIDA
Yahan koi jumla nahi banta jo model ko hidayat de. Jo cheez jumla hai wo server
ke nuskhe mein hai; yahan sirf wo qeematein jin se nuskha apna jumla chunta hai.
Naya haqaiq jorna ho to pehle server ka nuskha (voice.js) use maane, phir yahan.

BARABARI KA SABOOT
tests/prompt_goldens.py har haalat mein dono banata hai — purana poora prompt
(prompt_master/) aur ye haqaiq — aur gateway ka test (test-prompts.mjs) dekhta hai ke
nuskha(haqaiq) harf-ba-harf wohi prompt hai.
"""

from __future__ import annotations

import base64
import json
import re
import time
from collections.abc import Callable
from typing import Any

from stonic_voice.config import Settings, agent_tools, pc_values

ENVELOPE_VERSION = "1"
RECIPE_AGENT = "voice.agent"  # New voice ka dimagh
RECIPE_WORK = "voice.work"    # Classic ka kaam
# Sirf baat wala dimagh (jab dimagh Claude Code harness par na ho): gateway ke
# `/v1/chat/completions` se jata hai (Pipecat prompt ko pehla `system` message banata hai).
RECIPE_TALK = "voice.talk"
# Engine ke APNE tools ke bayan (screen ke haath screen.py, naam ka tool life.py, Your world
# ki search world.py): har `description` ki jagah ek parchi; asal lafz gateway lagata hai.
RECIPE_TOOL = "voice.tool"
# Raasta khulte hi dimagh ko pehla ishara (user ke role mein — baat-cheet user ke paigham
# se hi shuru ho sakti hai): salaam, wapsi, ya saanjhe waqt ke hisaab se (life.py).
RECIPE_OPEN = "voice.open"
# User ke jumle ke saath (ya khamoshi mein akele) dimagh ke liye note — floor.py ka
# "moment", kaam ke beech jumla, ruka kaam, peeche chalte kaam, shor, khamoshi ke moqe.
RECIPE_CUE = "voice.cue"
# Apni key par munh (tts_gemini.LiveSpeech): Gemini Live ko "sirf ye line bolo" ki hidayat.
RECIPE_MOUTH = "voice.mouth"

# Raasta khulne ka ishara user ki baat nahi: na "moment" ka note, na doosre jumle se jor
# (agent_service.py), na user ki baat ki ginti (agent.py).
_OPEN_PREFIX = f"@@STONIC:{ENVELOPE_VERSION}:{RECIPE_OPEN}:"


def marker(recipe: str, facts: dict[str, Any]) -> str:
    """Parchi. Ek hi haqaiq = hamesha ek hi harf (dict ki tarteeb likhne wali tarteeb hai),
    is liye model ki cache har turn par waise hi lagti hai jaise poore prompt par lagti thi."""
    blob = json.dumps(facts, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return f"@@STONIC:{ENVELOPE_VERSION}:{recipe}:{base64.urlsafe_b64encode(blob).decode('ascii').rstrip('=')}@@"


def base_facts(settings: Settings) -> dict[str, Any]:
    """Bolne wale prompt (prompt.md) ke haqaiq: kirdar, likhai, zubaan."""
    character, language = settings.character, settings.language
    return {
        "id": character.id,
        "name": character.name,
        "gender": character.gender,
        "prompt": character.prompt,
        "script": settings.voice.script,
        "language": None if language is None else {"name": language.name, "native": language.native, "script": language.script},
        "unnamed": bool(settings.life is not None and settings.life.needs_name),
    }


def history_facts(settings: Settings) -> list[list[str]]:
    return [[turn.role, turn.text] for turn in settings.agent.history]


def agent_facts(settings: Settings, with_history: bool = True, now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    agent = settings.agent
    return {
        "base": base_facts(settings),
        "screen": settings.screen_pointing if settings.uses_screen else "",
        "tools": [tool.name for tool in agent_tools(settings)],
        "skills": {"on": settings.skills.on, "dir": settings.skills.dir},
        "pc": pc_values(settings, now),
        "life": settings.life.server_facts(now) if settings.life is not None else None,
        "floor": settings.uses_floor,
        "awareness": agent.awareness,
        "memory": agent.memory,
        "memory_dir": bool(agent.memory_dir),
        "history": history_facts(settings) if with_history else [],
    }


def work_facts(settings: Settings, now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    return {
        "screen": settings.screen_pointing if settings.uses_screen else "",
        "skills": {"on": settings.skills.on, "dir": settings.skills.dir},
        "pc": pc_values(settings, now),
    }


def talk_facts(settings: Settings, now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    return {
        "base": base_facts(settings),
        "life": settings.life.server_facts(now) if settings.life is not None else None,
        "awareness": settings.agent.awareness,
        "user": settings.agent.user_name,
        "history": history_facts(settings),
    }


def agent_marker(settings: Settings, with_history: bool = True, now: float | None = None) -> str:
    return marker(RECIPE_AGENT, agent_facts(settings, with_history, now))


def work_marker(settings: Settings, now: float | None = None) -> str:
    return marker(RECIPE_WORK, work_facts(settings, now))


def talk_marker(settings: Settings, now: float | None = None) -> str:
    return marker(RECIPE_TALK, talk_facts(settings, now))


# ── Engine ke apne tools ke bayan ───────────────────────────────────────────
#
# Tool ka naam, us ke arguments ki qismein aur hadein engine mein hi rehti hain — un ke
# baghair engine tool chala hi nahi sakta, aur un mein koi hidayat nahi. Jo cheez hidayat
# hai wo `description` ka matn hai: tool ka apna, aur har argument ka.
#
# Pata (wohi tareeqa jo app ke tools ka hai — src/ai-tools/hollow-walk.ts):
#     ''              tool ka apna bayan
#     '$'             arguments ke object ka bayan
#     'target'        argument `target`
#     'notes[]'       fehrist `notes` ka har rukn
#     'notes[].title' us rukn ka khana `title`

_PLAIN_NAME = re.compile(r"^[A-Za-z0-9_-]+$")


def map_descriptions(node: Any, path: str, visit: Callable[[str, str], str]) -> Any:
    """Dhanche ki naqal jis mein har `description` ka matn `visit(pata, lafz)` ka jawab hai.
    Khanon ki tarteeb wohi rehti hai (model ko jane wala JSON harf-ba-harf mile). Asal nahi badalta."""
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key == "description" and isinstance(value, str):
            out[key] = visit(path, value)
        elif key == "properties" and isinstance(value, dict):
            properties: dict[str, Any] = {}
            for name, child in value.items():
                # Naam mein '.' ya '[' aaye to pata do matlab de sakta hai — aisa naam banne hi na do.
                if not isinstance(name, str) or not _PLAIN_NAME.match(name):
                    raise ValueError(f"tool ke argument ka naam pate mein nahi aa sakta: {name!r}")
                properties[name] = map_descriptions(child, name if path == "$" else f"{path}.{name}", visit)
            out[key] = properties
        elif key == "items":
            out[key] = map_descriptions(value, f"{path}[]", visit)
        else:
            out[key] = value
    return out


def tool_texts(description: str, schema: Any) -> dict[str, str]:
    """Tool ke saare bayan: pata → lafz."""
    found: dict[str, str] = {"": description}

    def visit(path: str, text: str) -> str:
        if path in found:
            raise ValueError(f"tool ke bayan ka pata do dafa: {path!r}")
        found[path] = text
        return text

    map_descriptions(schema, "$", visit)
    return found


def count_descriptions(node: Any) -> int:
    """Dhanche mein kitne `description` matn hain — `map_descriptions` in sab tak pohanchta hai? (jaanch ke liye)"""
    if isinstance(node, list):
        return sum(count_descriptions(item) for item in node)
    if not isinstance(node, dict):
        return 0
    return sum(1 if key == "description" and isinstance(value, str) else count_descriptions(value) for key, value in node.items())


def tool_marker(group: str, variant: str, tool: str, path: str) -> str:
    """Ek bayan ki parchi. `group` = kis ke tools ("screen" | "life" | "world"); `variant` = usi
    tool ki shakl (screen: nishane ka tareeqa — "claude" | "grid" | "uitars"; baqi '')."""
    return marker(RECIPE_TOOL, {"g": group, "v": variant, "t": tool, "p": path})


def hollow_tool(group: str, variant: str, name: str, schema: Any) -> tuple[str, Any]:
    """(tool ke bayan ki parchi, arguments ka dhancha jis mein har bayan parchi hai)."""
    return tool_marker(group, variant, name, ""), map_descriptions(schema, "$", lambda path, _text: tool_marker(group, variant, name, path))


# ── Dimagh ko kya diya jaye: hamesha parchi ─────────────────────────────────
#
# Engine ke paas poora prompt hai hi nahi — har raasta (Stonic Cloud aur apni keys) gateway
# se guzarta hai, aur gateway parchi bharta hai. Purana "engine ka apna matn" ab nahi.


def agent_prompt(settings: Settings, with_history: bool = True) -> str:
    """New voice ke dimagh ka system prompt (parchi)."""
    return agent_marker(settings, with_history)


def work_prompt(settings: Settings) -> str:
    """Classic ke kaam wale dimagh ka system prompt (parchi)."""
    return work_marker(settings)


def talk_prompt(settings: Settings) -> str:
    """Sirf baat wale dimagh ka system prompt (parchi)."""
    return talk_marker(settings)


# ── User ke paigham ki parchiyan (voice.open / voice.cue) ───────────────────


def opening_cue(settings: Settings, resumed: bool = False, now: float | None = None) -> str:
    """Raasta khulte hi dimagh ko pehla ishara: nayi chat par salaam, purani par wahin se.

    `resumed`: dimagh ne is chat ki notebook khol li (agent.py) — pichli baat us ke paas hai.
    Saanjhe waqt (life.py) ke saath har kirdar pehli baat / thori der / dino baad ka farq jaanta hai.
    """
    if resumed or settings.agent.history:
        facts: dict[str, Any] = {"kind": "resume"}
    elif settings.life is not None:
        facts = settings.life.opening_facts(now)
    else:
        facts = {"kind": "greet"}
    return marker(RECIPE_OPEN, facts)


def is_opening_cue(text: str) -> bool:
    return str(text or "").lstrip().startswith(_OPEN_PREFIX)


def cue_marker(notes: list[dict[str, Any]]) -> str:
    """Ek ya zyada note (floor.py / agent.py ke haqaiq) ek parchi mein — gateway inhein
    usi tarteeb mein, khali line se alag, jumlon mein badalta hai."""
    return marker(RECIPE_CUE, {"notes": notes})


def mouth_marker() -> str:
    """Live munh ki hidayat ki parchi (koi haqaiq nahi)."""
    return marker(RECIPE_MOUTH, {})
