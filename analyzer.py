import json
import re

import anthropic

from config import ANTHROPIC_API_KEY
from researcher import ProtocolResearch

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
MODEL = "claude-haiku-4-5-20251001"


def _llm(prompt: str, temperature: float = 0.4, max_tokens: int = 2500) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text or ""


def _format_research(p: ProtocolResearch) -> str:
    news_block = "\n".join(f"  - {n}" for n in p.news[:10]) if p.news else "  (none found)"
    tvl_line = p.tvl
    if p.tvl_trend:
        tvl_line += f"  |  30-day trend: {p.tvl_trend}"

    return f"""### {p.name}

** USER-PROVIDED CONTEXT (treat as most reliable) **
{p.user_context or "(none provided)"}

Homepage:
{p.website_text or "(no homepage data)"}

Additional Pages (/about, /mission etc.):
{p.extra_pages or "(none fetched)"}

CoinGecko Description:
{p.coingecko_desc or "(none)"}

TVL: {tvl_line}

Recent News:
{news_block}

Twitter/Social Context:
{p.twitter_bio or "(none)"}
"""


def _parse_json(raw: str) -> dict:
    raw = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw)
    raw = re.sub(r"```(?:json)?\s*", "", raw)
    raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE)
    raw = raw.strip()
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        raw = match.group(0)
    return json.loads(raw)


def _call1_competitive_intelligence(research_text: str, all_names: list[str]) -> dict:
    prompt = f"""You are a Web3 competitive intelligence analyst. Analyse the research below and return ONLY a JSON object.

IMPORTANT: User-provided context is marked as the most reliable source — weight it heavily over scraped data.
If data is missing or unclear, say so explicitly rather than inferring.

--- RESEARCH DATA ---
{research_text}
--- END RESEARCH ---

Return this exact JSON:
{{
  "protocols": [
    {{
      "name": "protocol name",
      "actual_narrative": "the story they are actually telling — specific, not generic",
      "claimed_territory": "the emotional or conceptual space they own in the audience's mind",
      "target_audience_primary": "most specific description of their primary target",
      "target_audience_secondary": "secondary audience they also address",
      "archetype": "one of: Infrastructure | Democratization | Legitimacy | Community | Category Creator | Contrarian",
      "exploitable_weakness": "where their positioning creates cognitive dissonance, alienates a segment, or makes a promise they cannot keep — be specific, not obvious",
      "strongest_proof_point": "their single most credible claim backed by evidence in the data",
      "narrative_credibility": 7,
      "data_quality": "high | medium | low — how much actual data supported this protocol's analysis"
    }}
  ],
  "crowded_territory": ["narrative territory that 2 or more protocols are actively fighting over"],
  "competitive_dynamics": "2-3 sentences on how these protocols are positioning against each other right now — be specific"
}}

Include ALL of these protocols: {", ".join(all_names)}
Be specific and contrarian. If data was missing for a protocol, reflect that in data_quality. Return ONLY the JSON."""

    return _parse_json(_llm(prompt, temperature=0.3, max_tokens=2000))


def _call2_strategic_positioning(
    research_text: str,
    your_name: str,
    competitor_names: list[str],
    call1: dict,
) -> dict:
    prompt = f"""You are a Web3 positioning strategist. Using the research and competitive intelligence below, develop the strategic positioning for {your_name}. Return ONLY a JSON object.

IMPORTANT: User-provided context is the most reliable source — treat it as ground truth.
Where data is thin, acknowledge the gap rather than filling it with assumptions.

YOUR PROTOCOL: {your_name}
COMPETITORS: {", ".join(competitor_names) if competitor_names else "none"}

--- RESEARCH ---
{research_text}
--- END RESEARCH ---

--- COMPETITIVE INTELLIGENCE ---
{json.dumps(call1, indent=2)}
--- END INTELLIGENCE ---

Return this exact JSON:
{{
  "executive_summary": "3 sentences: state of competitive landscape, key strategic tension, specific opportunity for {your_name}",
  "white_space": {{
    "underserved_audience": "specific group not being served well",
    "unmet_need": "specific job-to-be-done nobody is addressing",
    "emotional_territory": "the feeling or identity that is unclaimed",
    "why_unclaimed": "why competitors have left this space open"
  }},
  "positioning_options": [
    {{
      "name": "short name for this direction",
      "archetype": "which narrative archetype",
      "core_claim": "the central claim in one sentence",
      "rationale": "why this could work for {your_name} — be specific",
      "risk": "why this could fail — be honest"
    }},
    {{
      "name": "...",
      "archetype": "...",
      "core_claim": "...",
      "rationale": "...",
      "risk": "..."
    }},
    {{
      "name": "...",
      "archetype": "...",
      "core_claim": "...",
      "rationale": "...",
      "risk": "..."
    }}
  ],
  "recommended_option": "name of recommended option and 2 sentences on why it wins",
  "positioning_framework": {{
    "target": "specific person — their context, motivation, what they are trying to achieve",
    "insight": "the tension or uncomfortable truth they experience that {your_name} resolves",
    "claim": "what {your_name} uniquely offers — a transformation, not a feature",
    "proof": "the single most specific and verifiable piece of evidence",
    "enemy": "what {your_name} stands against"
  }},
  "positioning_axes": {{
    "x_axis": "Left Label ← → Right Label",
    "y_axis": "Top Label ↑ ↓ Bottom Label"
  }},
  "protocol_positions": [
    {{"name": "protocol name", "x": 0, "y": 0}}
  ]
}}

positioning_options must have exactly 3 distinct options with different archetypes.
protocol_positions must include ALL protocols with x and y as integers from -5 to +5.
Return ONLY the JSON."""

    return _parse_json(_llm(prompt, temperature=0.4, max_tokens=3000))


def _call3_messaging_actionables(your_name: str, call1: dict, call2: dict) -> dict:
    prompt = f"""You are a Web3 brand strategist and copywriter. Build the full messaging framework for {your_name}. Return ONLY a JSON object.

--- COMPETITIVE INTELLIGENCE ---
{json.dumps(call1, indent=2)}
--- END INTELLIGENCE ---

--- POSITIONING STRATEGY ---
{json.dumps(call2, indent=2)}
--- END STRATEGY ---

Return this exact JSON:
{{
  "narrative_archetype": {{
    "chosen": "one of: Infrastructure | Democratization | Legitimacy | Community | Category Creator | Contrarian",
    "rationale": "why this archetype fits {your_name} — reference the competitive landscape",
    "how_to_embody": ["concrete way 1", "concrete way 2", "concrete way 3"]
  }},
  "message_ladder": {{
    "core_belief": "the philosophical reason {your_name} exists — one sentence, not a tagline",
    "category_claim": "the space {your_name} is defining or owning",
    "differentiator": "the specific reason to choose {your_name} over any alternative",
    "proof_point": "one concrete, verifiable piece of evidence",
    "cta": "what you want someone to feel, do, or say after encountering {your_name}"
  }},
  "audience_messages": [
    {{
      "audience": "Power users / traders",
      "hook": "opening line that earns their attention",
      "key_message": "the one thing they should walk away believing",
      "proof": "what makes this credible to this specific audience",
      "cta": "specific action"
    }},
    {{
      "audience": "Retail / mainstream users",
      "hook": "...",
      "key_message": "...",
      "proof": "...",
      "cta": "..."
    }},
    {{
      "audience": "Builders / investors",
      "hook": "...",
      "key_message": "...",
      "proof": "...",
      "cta": "..."
    }}
  ],
  "copy_examples": {{
    "tweet_1": "a tweet in the voice of {your_name} — punchy, specific, no hashtags",
    "tweet_2": "a second tweet with a different angle",
    "tweet_3": "a third tweet — contrarian or challenges a common assumption",
    "press_release_lede": "first sentence of a press release — specific, newsworthy"
  }},
  "narrative_stress_test": [
    {{
      "objection": "the most damaging criticism or FUD directed at {your_name}",
      "response": "how the positioning addresses or reframes this — be specific"
    }},
    {{
      "objection": "second most common concern",
      "response": "..."
    }},
    {{
      "objection": "a concern from a competitor's narrative that undermines {your_name}",
      "response": "..."
    }}
  ],
  "thirty_day_sprint": [
    {{
      "week": 1,
      "focus": "theme and goal",
      "actions": ["action 1", "action 2", "action 3"]
    }},
    {{"week": 2, "focus": "...", "actions": ["...", "...", "..."]}},
    {{"week": 3, "focus": "...", "actions": ["...", "...", "..."]}},
    {{"week": 4, "focus": "...", "actions": ["...", "...", "..."]}}
  ],
  "angles_to_avoid": [
    {{
      "angle": "the angle to avoid",
      "reason": "who already owns it or why it backfires for {your_name}"
    }},
    {{"angle": "...", "reason": "..."}},
    {{"angle": "...", "reason": "..."}}
  ]
}}

Be specific, opinionated, and Web3-native. Write copy examples as if you are the brand. Return ONLY the JSON."""

    return _parse_json(_llm(prompt, temperature=0.5, max_tokens=4000))


def _call4_verification(your_name: str, research_text: str, full_analysis: dict) -> dict:
    prompt = f"""You are a fact-checking analyst reviewing a competitive positioning report for {your_name}.

Below is the raw research data that was used, followed by the analysis generated from it.
Your job is to identify where the analysis made confident claims that are NOT clearly supported by the research data.

--- RAW RESEARCH DATA ---
{research_text}
--- END RESEARCH ---

--- GENERATED ANALYSIS (to review) ---
{json.dumps(full_analysis, indent=2)[:6000]}
--- END ANALYSIS ---

Return ONLY this JSON:
{{
  "overall_confidence": "high | medium | low",
  "confidence_rationale": "1-2 sentences on the overall data quality and how much the analysis relied on inference vs actual data",
  "uncertain_claims": [
    {{
      "claim": "the specific claim from the analysis that is uncertain",
      "section": "which section it appears in",
      "issue": "why this is likely inferred rather than data-backed",
      "how_to_verify": "the specific action the user can take to confirm or correct this"
    }}
  ],
  "data_gaps": [
    "important data that was missing and would have changed the analysis"
  ],
  "well_supported": [
    "claims or sections that ARE well-supported by actual data"
  ],
  "priority_checks": [
    "the 3 most important things the user must verify before using this report"
  ]
}}

Be rigorous. Flag anything that smells like plausible-sounding inference. Return ONLY the JSON."""

    return _parse_json(_llm(prompt, temperature=0.2, max_tokens=2000))


def analyze(your_protocol: ProtocolResearch, competitors: list[ProtocolResearch]) -> dict:
    all_protocols = [your_protocol] + competitors
    research_text = "\n\n".join(_format_research(p) for p in all_protocols)
    all_names = [p.name for p in all_protocols]
    competitor_names = [c.name for c in competitors]

    print("  Step 1/4 — Competitive intelligence...", end=" ", flush=True)
    call1 = _call1_competitive_intelligence(research_text, all_names)
    print("✓")

    print("  Step 2/4 — Strategic positioning...", end=" ", flush=True)
    call2 = _call2_strategic_positioning(research_text, your_protocol.name, competitor_names, call1)
    print("✓")

    print("  Step 3/4 — Messaging & actionables...", end=" ", flush=True)
    call3 = _call3_messaging_actionables(your_protocol.name, call1, call2)
    print("✓")

    full_analysis = {**call1, **call2, **call3}

    print("  Step 4/4 — Verification & confidence check...", end=" ", flush=True)
    try:
        verification = _call4_verification(your_protocol.name, research_text, full_analysis)
        full_analysis["verification"] = verification
    except Exception as e:
        full_analysis["verification"] = {
            "overall_confidence": "unknown",
            "confidence_rationale": f"Verification call failed: {e}",
            "uncertain_claims": [],
            "data_gaps": [],
            "well_supported": [],
            "priority_checks": [],
        }
    print("✓")

    return full_analysis
