import anthropic
from mock_data import SLACK_THREADS
from digest_engine import (
    Signal, ProjectContext,
    PROJECT_CONTEXT, DEFAULT_USER_PREFS,
    ingest, process_messages, extract_signals, rank_for_role,
)
from typing import List, Tuple

client = anthropic.Anthropic()

ROLE_NAMES = {
    "ME":  "Mechanical Engineer",
    "EE":  "Electrical Engineer",
    "SCM": "Supply Chain Manager",
    "EM":  "Engineering Manager",
    "PM":  "Product Manager",
}

SECTION_ORDER  = ["blocker", "risk", "decision", "action_item", "fyi"]
SECTION_LABELS = {
    "blocker":     "🚨 BLOCKERS",
    "risk":        "⚠️  RISKS",
    "decision":    "✅ DECISIONS",
    "action_item": "📋 ACTION ITEMS",
    "fyi":         "ℹ️  FYI",
}

# ════════════════════════════════════════════════════════════════════════════════
#  RANKING + SUMMARIZATION
# ════════════════════════════════════════════════════════════════════════════════

def summarize_for_role(signal: Signal, role: str, ctx: ProjectContext) -> str:
    """Call Claude Haiku to write one role-framed sentence per signal."""
    conversation = "\n".join(
        f"{m['author']} ({m['role']}): {m['text']}"
        for m in signal.raw_messages
    )
    milestones_str = ", ".join(f"{k}: {v}" for k, v in ctx.milestones.items())
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=80,
        system=(
            f"You write one-sentence digest summaries for a robotics hardware team. "
            f"Tell the {ROLE_NAMES[role]} exactly why this Slack thread matters to them. "
            f"Name the specific component, risk, or deadline. "
            f"Project phase: {ctx.phase}. Key milestones: {milestones_str}. 35 words max."
        ),
        messages=[{"role": "user", "content": conversation}],
    )
    return response.content[0].text.strip()


# ════════════════════════════════════════════════════════════════════════════════
#  DAILY DIGEST DELIVERY
# ════════════════════════════════════════════════════════════════════════════════

def deliver_digest(
    role: str,
    ranked: List[Tuple[Signal, float]],
    ctx: ProjectContext,
) -> None:
    """Delivery layer — currently prints to stdout as a mock Slack DM.
    Production: post to Slack DM / send email / push to web dashboard.
    """
    milestone_line = "  ".join(f"{k}: {v}" for k, v in ctx.milestones.items())
    print(f"\n{'=' * 62}")
    print(f"  DAILY DIGEST  —  {ROLE_NAMES[role]}")
    print(f"  Phase: {ctx.phase.upper()}  |  {milestone_line}")
    print(f"{'=' * 62}")

    buckets: dict = {k: [] for k in SECTION_ORDER}
    for signal, score in ranked:
        buckets[signal.signal_type].append((signal, score))

    for sig_type in SECTION_ORDER:
        items = buckets[sig_type]
        if not items:
            continue
        print(f"\n{SECTION_LABELS[sig_type]}")
        for signal, _ in items:
            summary = summarize_for_role(signal, role, ctx)
            comps = ", ".join(signal.components) if signal.components else "general"
            print(f"  {signal.channel}  [{comps}]")
            print(f"  → {summary}")


# ════════════════════════════════════════════════════════════════════════════════
#  PIPELINE ORCHESTRATION
# ════════════════════════════════════════════════════════════════════════════════

def main() -> None:
    ctx = PROJECT_CONTEXT

    # 1. Slack Ingestion Service
    raw_threads = ingest(SLACK_THREADS)

    # 2. Message Processing Pipeline
    threads = process_messages(raw_threads)

    # 3. Signal Extraction
    signals = extract_signals(threads, ctx)

    print(f"\nEverCurrent Daily Digest  |  phase: {ctx.phase}")
    print(f"Processed {len(threads)} threads → {len(signals)} signals extracted")

    # 4. Personalization + Ranking + Summarization + Delivery (per role)
    for role in ["ME", "EE", "SCM", "EM", "PM"]:
        prefs = DEFAULT_USER_PREFS[role]
        ranked = rank_for_role(signals, role, ctx, prefs, top_n=4)
        deliver_digest(role, ranked, ctx)

    print(f"\n{'=' * 62}\n")


if __name__ == "__main__":
    main()
