import re
from dataclasses import dataclass, field
from typing import List, Dict, Tuple

# ════════════════════════════════════════════════════════════════════════════════
#  DATA MODELS
# ════════════════════════════════════════════════════════════════════════════════

@dataclass
class Signal:
    thread_id: str
    channel: str
    signal_type: str        # blocker | risk | decision | action_item | fyi
    urgency: float          # 0.0 – 1.0
    components: List[str]
    affected_roles: List[str]
    raw_messages: List[dict]

@dataclass
class ProjectContext:
    phase: str                              # design | prototype | validation | production
    milestones: Dict[str, str]              # milestone name → ISO date
    component_owners: Dict[str, str]        # component → primary role
    dependency_graph: Dict[str, List[str]]  # component → downstream components it affects

@dataclass
class UserPreferences:
    role: str
    focus_components: List[str]                              # components actively owned
    learned_weights: Dict[str, float] = field(default_factory=dict)  # signal_type → multiplier


# ════════════════════════════════════════════════════════════════════════════════
#  PROJECT CONTEXT ENGINE
# ════════════════════════════════════════════════════════════════════════════════

PROJECT_CONTEXT = ProjectContext(
    phase="prototype",
    milestones={
        "PCB freeze": "2024-01-19",
        "EVT build":  "2024-02-15",
    },
    component_owners={
        "PCB": "EE", "MCU": "EE", "motor": "EE",
        "chassis": "ME", "thermal": "ME",
        "battery": "SCM", "connector": "SCM",
    },
    dependency_graph={
        "chassis": ["PCB", "connector"],  # chassis changes force PCB + connector re-check
        "thermal": ["PCB", "motor"],       # thermal issues flow into PCB layout and motor driver
        "MCU":     ["PCB"],                # MCU swap requires PCB re-validation
    },
)

def downstream_roles(components: List[str], ctx: ProjectContext) -> List[str]:
    """Return roles responsible for components downstream of the given ones."""
    downstream: set = set()
    for comp in components:
        for dep in ctx.dependency_graph.get(comp, []):
            owner = ctx.component_owners.get(dep)
            if owner:
                downstream.add(owner)
    return list(downstream)


# ════════════════════════════════════════════════════════════════════════════════
#  PERSONALIZATION ENGINE  —  weight tables + user prefs + feedback loop
# ════════════════════════════════════════════════════════════════════════════════

# How much each signal type matters at each project phase
PHASE_SIGNAL_WEIGHTS: Dict[str, Dict[str, float]] = {
    "blocker":     {"design": 0.6, "prototype": 1.0, "validation": 1.0, "production": 1.0},
    "risk":        {"design": 0.7, "prototype": 0.9, "validation": 1.0, "production": 1.0},
    "decision":    {"design": 1.0, "prototype": 0.8, "validation": 0.6, "production": 0.5},
    "action_item": {"design": 0.8, "prototype": 1.0, "validation": 1.0, "production": 0.9},
    "fyi":         {"design": 0.5, "prototype": 0.5, "validation": 0.4, "production": 0.3},
}

# Base signal-type preference weights per role
ROLE_SIGNAL_WEIGHTS: Dict[str, Dict[str, float]] = {
    "ME":  {"blocker": 1.0, "decision": 0.9, "risk": 0.8, "action_item": 1.0, "fyi": 0.3},
    "EE":  {"blocker": 1.0, "decision": 0.8, "risk": 0.9, "action_item": 1.0, "fyi": 0.4},
    "SCM": {"blocker": 0.9, "decision": 0.7, "risk": 1.0, "action_item": 0.8, "fyi": 0.5},
    "EM":  {"blocker": 1.0, "decision": 0.7, "risk": 0.9, "action_item": 0.9, "fyi": 0.4},
    "PM":  {"blocker": 0.9, "decision": 0.8, "risk": 0.9, "action_item": 0.7, "fyi": 0.6},
}

# Default per-user preferences (in production: loaded from user profile store)
DEFAULT_USER_PREFS: Dict[str, UserPreferences] = {
    "ME":  UserPreferences(role="ME",  focus_components=["chassis", "thermal"]),
    "EE":  UserPreferences(role="EE",  focus_components=["PCB", "MCU", "motor"]),
    "SCM": UserPreferences(role="SCM", focus_components=["battery", "connector"]),
    "EM":  UserPreferences(role="EM",  focus_components=[]),
    "PM":  UserPreferences(role="PM",  focus_components=[]),
}

def apply_feedback(prefs: UserPreferences, signal_type: str, thumbs_up: bool) -> None:
    """Shift learned weight for a signal type based on user feedback.
    Clamped to [0.5, 1.5] so drift never fully silences or dominates a category.
    """
    delta = 0.1 if thumbs_up else -0.1
    current = prefs.learned_weights.get(signal_type, 1.0)
    prefs.learned_weights[signal_type] = round(min(1.5, max(0.5, current + delta)), 2)


# ════════════════════════════════════════════════════════════════════════════════
#  SLACK INGESTION SERVICE
# ════════════════════════════════════════════════════════════════════════════════

def ingest(raw_threads: List[dict]) -> List[dict]:
    """Ingestion layer entry point.
    Production: poll Slack API for threads updated since last run timestamp.
    Prototype: pass-through from mock data.
    """
    return raw_threads


# ════════════════════════════════════════════════════════════════════════════════
#  MESSAGE PROCESSING PIPELINE
# ════════════════════════════════════════════════════════════════════════════════

_SLACK_NOISE = re.compile(r"<[^>]+>|:[a-z_]+:")  # Slack hyperlinks + :emoji: shortcodes

def _clean(text: str) -> str:
    return _SLACK_NOISE.sub("", text).strip()

def process_messages(threads: List[dict]) -> List[dict]:
    """Clean messages, remove bot noise, preserve thread grouping."""
    processed = []
    for thread in threads:
        clean_msgs = []
        for msg in thread["messages"]:
            text = _clean(msg["text"])
            if len(text) < 10:  # drop bot acks, empty messages, noise
                continue
            clean_msgs.append({**msg, "text": text})
        if clean_msgs:
            processed.append({**thread, "messages": clean_msgs})
    return processed


# ════════════════════════════════════════════════════════════════════════════════
#  SIGNAL EXTRACTION
# ════════════════════════════════════════════════════════════════════════════════

URGENCY_REACTIONS = {"🚨": 1.0, "❗": 0.85, "⚠️": 0.7, "🔥": 0.8, "😬": 0.5}

SIGNAL_PATTERNS: Dict[str, List[str]] = {
    "blocker": [
        r"\bblock(s|ed|ing)?\b", r"\bcan't proceed\b", r"\blead time\b",
        r"\bshortage\b", r"\bslip\b", r"\bdelay\b",
    ],
    "risk": [
        r"\brisk\b", r"\bthermal\b", r"\bworst.?case\b", r"\btolerance\b",
        r"\bqualif", r"\bsingle.source\b", r"\bip rating\b",
    ],
    "decision": [
        r"\bgoing with\b", r"\bagreed\b", r"\bpropos(e|ing)\b",
        r"\brecommend\b", r"\bapproved?\b",
    ],
    "action_item": [
        r"\bby eod\b", r"\bby friday\b", r"\bby tomorrow\b",
        r"\bassess\b", r"\bneed you\b", r"\bcan you\b",
    ],
}

COMPONENT_KEYWORDS: Dict[str, List[str]] = {
    "PCB":       ["pcb", "board", "gerber", "layout", "rev3", "schematic"],
    "MCU":       ["stm32", "mcu", "microcontroller", "f7", "h7"],
    "motor":     ["motor", "motor driver", "drivetrain"],
    "battery":   ["battery", "catl"],
    "chassis":   ["chassis", "frame", "enclosure", "tray"],
    "thermal":   ["thermal", "heatsink", "temperature", "junction temp"],
    "connector": ["connector", "j4", "cable"],
}

MENTION_TO_ROLE = {
    "@mike_ee": "EE", "@priya_ee": "EE",
    "@sarah_scm": "SCM",
    "@tom_me": "ME",
    "@alex_em": "EM",
    "@lisa_pm": "PM",
}

def _classify_type(text: str) -> str:
    scores = {
        t: sum(1 for p in patterns if re.search(p, text, re.IGNORECASE))
        for t, patterns in SIGNAL_PATTERNS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "fyi"

def _compute_urgency(thread: dict) -> float:
    all_reactions = [r for m in thread["messages"] for r in m.get("reactions", [])]
    reaction_score = max((URGENCY_REACTIONS.get(r, 0) for r in all_reactions), default=0.2)
    reply_boost = min(len(thread["messages"]) * 0.08, 0.3)
    return min(reaction_score + reply_boost, 1.0)

def _tag_components(text: str) -> List[str]:
    return [c for c, kws in COMPONENT_KEYWORDS.items() if any(k in text for k in kws)]

def extract_signals(threads: List[dict], ctx: ProjectContext) -> List[Signal]:
    signals = []
    for thread in threads:
        full_text = " ".join(m["text"] for m in thread["messages"]).lower()

        poster_roles = list({m["role"] for m in thread["messages"]})
        all_mentions = [m for msg in thread["messages"] for m in msg.get("mentions", [])]
        mentioned_roles = list({MENTION_TO_ROLE[m] for m in all_mentions if m in MENTION_TO_ROLE})
        components = _tag_components(full_text)
        dep_roles = downstream_roles(components, ctx)  # cross-role blast radius

        signals.append(Signal(
            thread_id=thread["thread_id"],
            channel=thread["channel"],
            signal_type=_classify_type(full_text),
            urgency=_compute_urgency(thread),
            components=components,
            affected_roles=list(set(poster_roles + mentioned_roles + dep_roles)),
            raw_messages=thread["messages"],
        ))
    return signals


# ════════════════════════════════════════════════════════════════════════════════
#  RANKING
# ════════════════════════════════════════════════════════════════════════════════

def score_for_role(
    signal: Signal,
    role: str,
    ctx: ProjectContext,
    prefs: UserPreferences,
) -> float:
    role_w       = ROLE_SIGNAL_WEIGHTS.get(role, {}).get(signal.signal_type, 0.5)
    phase_w      = PHASE_SIGNAL_WEIGHTS.get(signal.signal_type, {}).get(ctx.phase, 0.5)
    involve      = 1.3 if role in signal.affected_roles else 1.0
    blast        = 1.0 + len(signal.affected_roles) * 0.1
    focus_boost  = 1.2 if any(c in prefs.focus_components for c in signal.components) else 1.0
    feedback_w   = prefs.learned_weights.get(signal.signal_type, 1.0)
    return role_w * phase_w * signal.urgency * involve * blast * focus_boost * feedback_w


def rank_for_role(
    signals: List[Signal],
    role: str,
    ctx: ProjectContext,
    prefs: UserPreferences,
    top_n: int = 4,
) -> List[Tuple[Signal, float]]:
    scored = [(s, score_for_role(s, role, ctx, prefs)) for s in signals]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_n]
