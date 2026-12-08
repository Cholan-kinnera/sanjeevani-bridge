"""Deterministic red-flag rules: they set the urgency floor that the model can never lower.

Rules match English and Hinglish phrases in the user's own text and in the facts Gemini
extracted. They are deliberately over-sensitive: a false alarm costs a phone call,
a missed alarm can cost a life. Each rule cites the published guidance it follows.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass

from app.schemas import RuleHit, Source, Urgency

IFAM = "Indian First Aid Manual, 7th ed. (Indian Red Cross Society & St John Ambulance India, 2016)"
WHO_BEC = "WHO-ICRC Basic Emergency Care: approach to the acutely ill and injured (2018)"
SNAKE = "National Snakebite Management Protocol, MoHFW India (2009)"
RABIES = "National Guidelines for Rabies Prophylaxis, NCDC India (2019)"
TELE_MANAS = "Tele-MANAS national mental health helpline 14416, MoHFW India (2022)"

# "no chest pain", "denies any chest pain" / "seene mein dard nahi hai"
_NEGATED_BEFORE = re.compile(r"\b(no|denies|without|never)\b(\s+\w+){0,2}\s*$", re.I)
_NEGATED_AFTER = re.compile(r"^\s*(\w+\s+){0,2}(nahi|nahin|nhi)\s+(hai|he|tha|thi|hua|hui)\b", re.I)


@dataclass(frozen=True)
class Rule:
    rule_id: str
    label: str
    urgency: Urgency
    first_aid: str
    citation: str
    all_of: tuple[re.Pattern[str], ...]

    def matches(self, text: str) -> bool:
        return all(_has_affirmed_match(p, text) for p in self.all_of)


def _has_affirmed_match(pattern: re.Pattern[str], text: str) -> bool:
    for m in pattern.finditer(text):
        before, after = text[max(0, m.start() - 40) : m.start()], text[m.end() : m.end() + 30]
        if not (_NEGATED_BEFORE.search(before) or _NEGATED_AFTER.match(after)):
            return True
    return False


def _rule(
    rule_id: str, label: str, urgency: Urgency, first_aid: str, citation: str, *patterns: str
) -> Rule:
    compiled = tuple(re.compile(p, re.I) for p in patterns)
    return Rule(rule_id, label, urgency, first_aid, citation, compiled)


C, U = Urgency.CRITICAL, Urgency.URGENT

RULES: tuple[Rule, ...] = (
    _rule(
        "not_breathing",
        "Not breathing or choking",
        C,
        "If they are not breathing normally, start chest compressions (hard and fast, centre "
        "of the chest) and follow the 112 call-taker's instructions.",
        f"{IFAM}; {WHO_BEC}",
        r"not breathing|stopped breathing|can'?t breathe|cannot breathe|unable to breathe|"
        r"gasping|chok(e|ing)|saa?ns? (nahi|nahin|nhi) (aa|le)|saa?ns? (ruk|band)|dam ghut",
    ),
    _rule(
        "unresponsive",
        "Unconscious or not responding",
        C,
        "If unresponsive but breathing, turn them on their side (recovery position) and keep "
        "checking their breathing.",
        f"{IFAM}; {WHO_BEC}",
        r"unconscious|unresponsive|not responding|passed out|collapsed|fainted|behosh|"
        r"hosh (nahi|nahin|nhi)",
    ),
    _rule(
        "chest_pain",
        "Chest pain",
        C,
        "Keep them seated and at rest, loosen tight clothing, and do not let them walk.",
        IFAM,
        r"chest pain|pain in (the |his |her |my )?chest|chest (tightness|pressure|heaviness)|"
        r"heart attack|seen[ae] (mein|me|main) (bahut )?dard|chh?ati (mein|me) (bahut )?dard",
    ),
    _rule(
        "stroke_signs",
        "Possible stroke signs (face, arm, speech)",
        C,
        "Note the exact time the symptoms started. Give nothing to eat or drink.",
        f"{IFAM}; {WHO_BEC}",
        r"face (droop|drooping|tilted)|slurred speech|speech (is )?slurred|"
        r"one side (is )?(weak|numb)|(weak|numb)(ness)? (on|in) one side|"
        r"munh? (tedha|terha)|zuba+n (ladkhada|lad khada)|la[kq]wa|paraly[sz]|\bstroke\b",
    ),
    _rule(
        "severe_bleeding",
        "Severe bleeding",
        C,
        "Press firmly on the wound with a clean cloth and keep pressing; do not lift it to check.",
        IFAM,
        r"heavy bleeding|bleeding (heavily|a lot|badly|won'?t stop|not stopping)|"
        r"blood (everywhere|spurting|gushing)|bahut khoon|khoon (ruk|band) (nahi|nahin|nhi)",
    ),
    _rule(
        "vomiting_blood",
        "Vomiting blood",
        C,
        "Keep them lying on their side and give nothing by mouth.",
        WHO_BEC,
        r"vomit(ing|ed|s)? blood|blood in (the )?vomit|khoon ki ul?ti",
    ),
    _rule(
        "seizure",
        "Seizure or fits",
        C,
        "Move hard objects away. Do not hold them down or put anything in their mouth. "
        "Time the seizure.",
        IFAM,
        r"seizure|convuls|\bfits\b|having a fit|mirgi|daura pa?d|jhatke",
    ),
    _rule(
        "anaphylaxis",
        "Swelling of face, lips or throat",
        C,
        "If they have a prescribed adrenaline auto-injector, help them use it. Let them sit up "
        "if breathing is hard.",
        f"{IFAM}; {WHO_BEC}",
        r"(swelling|swollen) (of )?(the |his |her )?(face|lips?|tongue|throat)|"
        r"(face|lips?|tongue|throat) (is |are )?(swelling|swollen)|anaphyla|"
        r"(hoth|honth|gala|chehra) (sooj|suj)",
    ),
    _rule(
        "poisoning",
        "Poisoning or overdose",
        C,
        "Do not make them vomit. Keep the container, strip or bottle to show the doctors.",
        IFAM,
        r"poison|overdose|pesticide|kerosene|swallowed (acid|bleach|phenyl)|"
        r"too many (pills|tablets)|zeh?e?r|zahar|keetnashak",
    ),
    _rule(
        "snakebite",
        "Snakebite",
        C,
        "Keep them still and calm and the bitten limb immobilised. No tourniquet, no cutting "
        "or sucking the wound. Go to a hospital with anti-snake venom.",
        SNAKE,
        r"snake ?bite|bitten by (a )?snake|\bsa+n?p\b.{0,15}\bkaa?t",
    ),
    _rule(
        "electric_shock",
        "Electric shock",
        C,
        "Do not touch them until the power is switched off at the source.",
        IFAM,
        r"electric shock|electrocut|current (laga|lag gaya)|bijli ka (jhatka|current)",
    ),
    _rule(
        "self_harm",
        "Risk of self-harm",
        C,
        "Stay with them and remove anything they could use to harm themselves. "
        "Tele-MANAS (free, 24x7): 14416.",
        TELE_MANAS,
        r"suicid|kill (him|her|my|them)sel(f|ves)|end (his|her|my|their) life|self[- ]harm|"
        r"khudkushi|aatmahatya|marna chaht",
    ),
    _rule(
        "pregnancy_bleeding",
        "Bleeding in pregnancy",
        C,
        "Keep her lying down and go to the nearest hospital with a maternity unit.",
        WHO_BEC,
        r"pregnan|garbh|\bpet se\b",
        r"bleed|blood|khoon",
    ),
    _rule(
        "breathing_difficulty",
        "Difficulty breathing",
        U,
        "Help them sit upright and stay calm. If they use an inhaler, help them use it.",
        WHO_BEC,
        r"breathless|short(ness)? of breath|difficulty breathing|trouble breathing|wheez|"
        r"saa?ns? (phool|ful)|saa?ns? lene (mein|me) (dikkat|taklee?f)",
    ),
    _rule(
        "head_injury",
        "Head injury",
        U,
        "Keep them still and watch for vomiting, drowsiness or confusion; these mean call 112.",
        IFAM,
        r"head (injury|trauma)|hit (his|her|my|their|the) head|(fell|fall) on (his|her|my) head|"
        r"sa?i?r (pe|par|mein|me) chot",
    ),
    _rule(
        "burn",
        "Burn",
        U,
        "Cool the burn under cool running water for 20 minutes. No ice, toothpaste or ghee.",
        IFAM,
        r"\bburn(s|ed|t)?\b|scald|jal (gaya|gayi|gaye)|jhulas",
    ),
    _rule(
        "animal_bite",
        "Animal bite (rabies risk)",
        U,
        "Wash the wound with soap and running water for 15 minutes. Get anti-rabies "
        "treatment today.",
        RABIES,
        r"dog ?bite|bitten by (a )?(dog|monkey|cat)|(dog|monkey|cat) bit|"
        r"(kutt[ae]|bandar|billi) (ne )?kaa?t",
    ),
    _rule(
        "fracture",
        "Possible broken bone",
        U,
        "Do not move or straighten the injured part; support it as you found it.",
        IFAM,
        r"fracture|broken (bone|arm|leg|wrist|hip)|bone (is )?(sticking|visible)|haddi (toot|tut)",
    ),
    _rule(
        "low_sugar",
        "Low blood sugar",
        U,
        "If awake and able to swallow, give sugar, glucose or a sweet drink.",
        IFAM,
        r"low (blood )?sugar|sugar (is )?(low|down)|hypoglyc|sugar (kam|gir)",
    ),
    _rule(
        "infant_fever",
        "Fever in a baby",
        U,
        "Keep the baby lightly dressed and keep feeding; a baby under 3 months with fever "
        "needs a doctor today.",
        WHO_BEC,
        r"\bbaby\b|infant|newborn|\b\d{1,2} ?(months?|mahine) (old|ka|ki)|navjaat",
        r"fever|bukhar|temperature",
    ),
    _rule(
        "stiff_neck_fever",
        "Fever with stiff neck",
        U,
        "Do not wait for it to pass; see a doctor today.",
        WHO_BEC,
        r"stiff neck|neck (is )?stiff|gardan (akad|jakad)",
    ),
)


def evaluate(texts: Mapping[Source, str]) -> list[RuleHit]:
    """Return one hit per matching rule, most severe first, citing where it was found."""
    hits: list[RuleHit] = []
    for rule in RULES:
        source = next((s for s, text in texts.items() if rule.matches(text)), None)
        if source is not None:
            hits.append(
                RuleHit(
                    rule_id=rule.rule_id,
                    label=rule.label,
                    urgency=rule.urgency,
                    first_aid=rule.first_aid,
                    citation=rule.citation,
                    source=source,
                )
            )
    return sorted(hits, key=lambda h: -h.urgency.rank)


def urgency_floor(hits: list[RuleHit]) -> Urgency:
    return max((h.urgency for h in hits), key=lambda u: u.rank, default=Urgency.ROUTINE)
