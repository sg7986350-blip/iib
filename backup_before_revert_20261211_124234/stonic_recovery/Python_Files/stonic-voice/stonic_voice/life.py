"""Saanjha waqt: har kirdar ka EK jaisa "waqt ka ehsaas" + chand kirdaron ki khaas adaat.

Yaadash (kya yaad rakhna hai) yahan NAHI: wo Claude ki official auto memory hai —
dimagh BAAT KE DAURAN khud tay karta hai ke kya likhna hai, aur har likhai / tarmeem /
mitana chat mein tool ki tarah nazar aata hai (Usman ka faisla, 30 Oct 2026: "call
band hone par chupke se memory nahi — baat ke dauran, jab bhi zaroori lage, foran").
Is liye call ke baad koi chhupi baari nahi, aur koi alag journal nahi.

Ye file sirf do cheezein deti hai:

    Waqt     .talks.json — CODE likhta hai (AI nahi): pehli baat-cheet kab, kitni
             baatein, aakhri baat kab aur kis kirdar ke saath, har kirdar ki apni
             ginti. Prompt aur pehla ishara asli faasla jaante hain ("2 din baad").
             Sab kirdaron ka ek jaisa.
    Adaat    `TRAITS` (neeche): `names_herself` (naam khud chunti hai — `choose_my_name`,
             chat mein "Choosing a name"), `first_moment` (pehli baat = zindagi ka pehla
             lamha). Abhi sirf Soulmate. Kirdar ke usool (shakhsiyat ka izafa) server par
             hain (gateway ka nuskha, kirdar ki id se) — PC par sirf ye do haan / na.

Prompt ka koi jumla yahan NAHI (server_prompt.py ka qaida): "## Your time together" aur
pehla ishara gateway banata hai — yahan se sirf haqaiq (`server_facts`, `opening_facts`).

Jagah: yaadash ka folder (`memory_dir`) — EK folder (unified-file-memory).
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from loguru import logger

FACTS_FILE = ".talks.json"  # chhupi: sirf code likhta hai (safety.py chhupi file par model ka haath rokta hai)

NAME_MIN, NAME_MAX = 2, 24
# Naam: huroof (har zubaan), beech mein ek space / - / ' — aur kuch nahi.
_NAME = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+){0,2}$")
_CHARACTER_ID = re.compile(r"[a-z0-9_-]{1,64}")

# Itni der se kam ka faasla = wohi baat jari (naya salaam nahi).
CONTINUE_GAP_SECS = 15 * 60

# Naam ka tool (agent.py `_name_tool`): naam aur arguments ka dhancha. Bayan (`description`)
# khali hain: har ek ki jagah parchi jati hai (server_prompt.hollow_tool, nuskha voice.tool) —
# asal lafz gateway lagata hai. Khanon ki tarteeb wohi rehni chahiye jo server ke matn ki hai
# (tests/prompt_goldens.py dono ko milata hai).
NAME_TOOL = "choose_my_name"
NAME_TOOL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"name": {"type": "string", "description": ""}},
    "required": ["name"],
}


# ── Kirdar ki adaat ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Traits:
    """Kirdar ki apni adaat (sirf haan / na). Yaadash nahi — wo sab ki ek hai."""

    names_herself: bool = False
    first_moment: bool = False


# Jin kirdaron ki khaas adaat hai (id = app ka character id, src/config/soul-config.ts).
# Server ka nuskha (voice.js, characters.json `life`) inhi do qeematon par chalta hai —
# selftest dono ko milata hai.
TRAITS: dict[str, Traits] = {
    "female_soulmate": Traits(names_herself=True, first_moment=True),
}


def character_traits(character_id: str) -> Traits | None:
    """Is kirdar ki khaas adaat? None = aam kirdar."""
    if not _CHARACTER_ID.fullmatch(character_id or ""):
        return None
    return TRAITS.get(character_id)


def clean_name(raw: Any) -> str:
    """Kirdar ka chuna hua naam — saaf, chhota, sirf huroof. Ghalat ho to khali."""
    name = " ".join(str(raw or "").split()).strip(" .,!?\"'")
    if not (NAME_MIN <= len(name) <= NAME_MAX) or not _NAME.match(name):
        return ""
    return name[0].upper() + name[1:]


# ── Waqt (haqaiq ki shakl) ─────────────────────────────────────────────────


def _clock(epoch: float) -> str:
    return time.strftime("%A, %d %B %Y, %I:%M %p", time.localtime(epoch))


def _day(epoch: float) -> str:
    return time.strftime("%d %B %Y", time.localtime(epoch))


def _days_between(first: float, now: float) -> int:
    """Calendar ke din (insaan aise ginta hai): kal shaam mile the = 1."""
    return max(0, (date.fromtimestamp(now) - date.fromtimestamp(first)).days)


# ── Ek baat-cheet ki nazar se saanjha waqt ───────────────────────────────────


class Life:
    """Saanjha waqt (ek folder), is session ke kirdar ki nazar se. Har session taaza parhai."""

    def __init__(self, folder: Path, character_id: str, app_name: str = "", traits: Traits | None = None) -> None:
        self.folder = folder
        self.character_id = character_id
        self.traits = traits or Traits()
        self._facts = self._read_facts()
        if self.traits.names_herself:
            own = clean_name(self._mine().get("name"))
            given = clean_name(app_name)
            if given and given.lower() == "stonic":
                given = ""  # "Stonic" app ka naam hai, us ka nahi (soul-config characterIdentityName)
            # User ne app mein naam diya ho to wohi; warna us ka apna chuna hua.
            self.name = given or own
            # App ke paas naam nahi, magar us ne pehle chuna tha (app ka data mita / naya PC):
            # engine app ko dobara batata hai (agent.py `start`).
            self.name_from_facts = bool(own and not given)
        else:
            # Aam kirdar ka naam wohi jo app ne bheja (user ka diya hua, ya "Stonic" / "Jarvis").
            self.name = str(app_name or "").strip()
            self.name_from_facts = False

    # ── Parhna ──────────────────────────────────────────────────────────────

    @property
    def needs_name(self) -> bool:
        """Apna naam khud chunne wala kirdar, aur abhi tak naam nahi."""
        return self.traits.names_herself and not self.name

    @property
    def facts_path(self) -> Path:
        return self.folder / FACTS_FILE

    @property
    def talks(self) -> int:
        """Kul baat-cheetein (har kirdar ki)."""
        return int(self._facts.get("talks") or 0)

    @property
    def first_meeting(self) -> bool:
        """User ne Stonic se kabhi baat hi nahi ki."""
        return self.talks == 0

    @property
    def first_with_me(self) -> bool:
        """Is kirdar ke saath pehli baat-cheet (doosron se baat ho chuki ho to bhi)."""
        return int(self._mine().get("talks") or 0) == 0

    def _mine(self) -> dict[str, Any]:
        characters = self._facts.get("characters")
        mine = characters.get(self.character_id) if isinstance(characters, dict) else None
        return mine if isinstance(mine, dict) else {}

    def _read_facts(self) -> dict[str, Any]:
        try:
            data = json.loads(self.facts_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as error:
            logger.warning(f"Life: {self.facts_path} kharab — naye sire se ({error})")
            return {}

    # ── Likhna (sirf code: waqt ka hisaab aur chuna hua naam) ───────────────

    def _write_facts(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        data = json.dumps(self._facts, ensure_ascii=False, indent=2)
        fd, temp = tempfile.mkstemp(prefix=".talks-", suffix=".tmp", dir=str(self.folder))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(data)
            os.replace(temp, self.facts_path)
        except Exception:
            try:
                os.unlink(temp)
            except OSError:
                pass
            raise

    def _character_record(self, facts: dict[str, Any]) -> dict[str, Any]:
        characters = facts.get("characters")
        if not isinstance(characters, dict):
            characters = facts["characters"] = {}
        mine = characters.get(self.character_id)
        if not isinstance(mine, dict):
            mine = characters[self.character_id] = {}
        return mine

    def set_name(self, raw: Any) -> str:
        """Us ka apna chuna hua naam mehfooz. Wapsi: saaf naam, ya khali (naam theek nahi)."""
        name = clean_name(raw)
        if not name:
            return ""
        facts = self._read_facts()  # isi dauran doosri session ne kuch likha ho
        mine = self._character_record(facts)
        mine["name"] = name
        mine["named_at"] = round(time.time())
        self._facts = facts
        self._write_facts()
        self.name = name
        self.name_from_facts = False
        logger.info(f"Life: {self.character_id} ne apna naam chuna — {name}")
        return name

    def record_talk(self, started_at: float, ended_at: float) -> None:
        """Ek asli baat-cheet hui (user bola): waqt ka hisaab taaza. Ghalti par baat-cheet nahi girti."""
        try:
            facts = self._read_facts()
            now = float(ended_at or time.time())
            start = float(started_at or now)
            minutes = max(0.0, now - start) / 60
            facts.setdefault("first_met", round(start))
            facts["talks"] = int(facts.get("talks") or 0) + 1
            facts["last_talk_end"] = round(now)
            facts["last_character"] = self.name or self.character_id
            facts["minutes"] = round(float(facts.get("minutes") or 0) + minutes, 1)
            mine = self._character_record(facts)
            mine.setdefault("first_met", round(start))
            mine["talks"] = int(mine.get("talks") or 0) + 1
            mine["last_talk_end"] = round(now)
            # App mein diya gaya naam (user ne badla) — haqaiq bhi wohi.
            if self.traits.names_herself and self.name and clean_name(mine.get("name")) != self.name:
                mine["name"] = self.name
            self._facts = facts
            self._write_facts()
        except Exception as error:  # noqa: BLE001
            logger.warning(f"Life: baat-cheet ka hisaab likha na ja saka — {type(error).__name__}: {error}")

    # ── Server ki parchi ke haqaiq ─────────────────────────────────────────

    def server_facts(self, now: float | None = None) -> dict[str, Any]:
        """Saanjhe waqt ke haqaiq, jumlon ke baghair — server par bharne wali parchi ke liye
        (server_prompt.py). Kirdar ke usool server apne paas se, kirdar ki id se, leta hai."""
        now = time.time() if now is None else now
        first = float(self._facts.get("first_met") or 0)
        last = float(self._facts.get("last_talk_end") or 0)
        return {
            "id": self.character_id,
            "name": self.name,
            "needs_name": self.needs_name,
            "first_with_me": self.first_with_me,
            "first_meeting": self.first_meeting,
            "talks": self.talks,
            "first_day": _day(first) if first else "",
            "first_days": _days_between(first, now) if first else 0,
            "last_gap": (now - last) if last else None,
            "last_clock": _clock(last) if last else "",
            "last_who": str(self._facts.get("last_character") or "").strip(),
        }

    def opening_facts(self, now: float | None = None) -> dict[str, Any]:
        """Raasta khulte hi pehle ishare ke haqaiq (nuskha voice.open — server_prompt.opening_cue):
        pehli baat-cheet, thori der baad, ya dino baad. Faisla yahin (PC ka waqt), jumla server par."""
        now = time.time() if now is None else now
        if self.traits.first_moment and self.first_with_me:
            return {"kind": "first-life"}
        if self.first_meeting:
            return {"kind": "greet"}
        last = float(self._facts.get("last_talk_end") or 0)
        if last and now - last < CONTINUE_GAP_SECS:
            return {"kind": "again"}
        return {"kind": "gap", "gap": (now - last) if last else None}


# ── Settings se ──────────────────────────────────────────────────────────────


def for_session(character_id: str, app_name: str, memory_dir: str, home: str) -> Life | None:
    """Is baat-cheet ki `Life`, ya None.

    Yaadash ka folder ho (asal app mein hamesha) to HAR kirdar ko — ek hi saanjha
    waqt ka hisaab. Yaadash band ho to sirf us kirdar ko jis ki khaas adaat hai
    (naam khud chunna), dimagh ke ghar mein; aam kirdar pehle jaisa.
    """
    traits = character_traits(character_id)
    if memory_dir:
        return Life(Path(memory_dir), character_id, app_name=app_name, traits=traits)
    if traits is not None:
        return Life(Path(home) / "life", character_id, app_name=app_name, traits=traits)
    return None
