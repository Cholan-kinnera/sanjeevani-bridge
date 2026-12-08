"""Turn the final urgency and rule hits into ordered, plain-language next steps."""

from app.schemas import ActionCard, Extraction, RuleHit, Urgency

ESCALATE = (
    "Call 112 at once if they get worse: trouble breathing, fainting, chest pain, "
    "confusion, a seizure or heavy bleeding."
)

LEAD_ACTION = {
    Urgency.CRITICAL: "Call 112 now (free, 24x7 emergency and ambulance).",
    Urgency.URGENT: "See a doctor or go to the nearest hospital emergency today.",
    Urgency.ROUTINE: "Book a doctor visit and show them the handover below.",
}


def final_urgency(floor: Urgency, extraction: Extraction | None) -> Urgency:
    """The model may raise urgency above the rule floor, never lower it."""
    if extraction is None or extraction.suggested_urgency.rank <= floor.rank:
        return floor
    return extraction.suggested_urgency


def build_card(
    floor: Urgency, hits: list[RuleHit], extraction: Extraction | None, warnings: list[str]
) -> ActionCard:
    urgency = final_urgency(floor, extraction)
    actions = [LEAD_ACTION[urgency], *dict.fromkeys(h.first_aid for h in hits)]
    if urgency is Urgency.CRITICAL:
        actions.append("Keep their medicines, reports and phone with them for the hospital.")
    else:
        actions.append(ESCALATE)
    return ActionCard(
        urgency=urgency,
        call_112=urgency is Urgency.CRITICAL,
        red_flags=hits,
        actions=actions,
        ai_actions=list(extraction.extra_actions) if extraction else [],
        extraction=extraction,
        warnings=warnings,
    )
