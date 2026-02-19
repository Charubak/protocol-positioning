#!/usr/bin/env python3.12
"""Protocol Positioning Matrix — CLI entry point"""

import json
import os
import sys
from datetime import date

from analyzer import analyze
from reporter import save_report, _slug
from researcher import research_protocol


def print_banner():
    print()
    print("╔═══════════════════════════════╗")
    print("║  Protocol Positioning Matrix  ║")
    print("╚═══════════════════════════════╝")
    print()


def prompt(label: str, required: bool = False) -> str:
    while True:
        value = input(label).strip()
        if value or not required:
            return value
        print("  (required — please enter a value)")


def save_research_json(
    your_protocol, competitors, reports_dir: str, slug: str, today: str
) -> str:
    all_protocols = [your_protocol] + competitors
    data = []
    for p in all_protocols:
        data.append({
            "name": p.name,
            "user_context": p.user_context,
            "tvl": p.tvl,
            "tvl_trend": p.tvl_trend,
            "coingecko_desc": p.coingecko_desc,
            "website_text": p.website_text,
            "extra_pages": p.extra_pages,
            "twitter_bio": p.twitter_bio,
            "news": p.news,
        })
    os.makedirs(reports_dir, exist_ok=True)
    path = os.path.join(reports_dir, f"research_{slug}_{today}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def main():
    print_banner()

    # ── Your protocol ────────────────────────────────────────────────────────
    your_name = prompt("Your protocol name: ", required=True)
    your_url = prompt(f"Your protocol website (leave blank to skip): ")
    your_context = prompt(
        f"Anything you know about {your_name} to add? (positioning, recent news, internal strategy — press Enter to skip): "
    )

    print()

    # ── Competitors ──────────────────────────────────────────────────────────
    competitors_input = []
    print("Add up to 5 competitors (press Enter with blank name when done):")
    for i in range(1, 6):
        comp_name = prompt(f"Competitor {i}: ")
        if not comp_name:
            break
        comp_url = prompt(f"  Website (optional): ")
        comp_context = prompt(
            f"  Anything you know about {comp_name}? (press Enter to skip): "
        )
        competitors_input.append((comp_name, comp_url, comp_context))

    total = 1 + len(competitors_input)
    print(f"\nResearching {total} protocol{'s' if total != 1 else ''}...")

    # ── Research ─────────────────────────────────────────────────────────────
    your_research = research_protocol(your_name, your_url, your_context)

    competitor_research = []
    for name, url, context in competitors_input:
        comp = research_protocol(name, url, context)
        competitor_research.append(comp)

    # ── Save raw research JSON ────────────────────────────────────────────────
    today = date.today().isoformat()
    slug = _slug(your_name)
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    research_path = save_research_json(
        your_research, competitor_research, reports_dir, slug, today
    )
    print(f"\n  Research data saved: {research_path}")

    # ── Analyse ──────────────────────────────────────────────────────────────
    print("\nAnalysing with Claude Haiku...")
    try:
        analysis = analyze(your_research, competitor_research)
    except Exception as e:
        print(f"\n✗ Analysis failed: {e}", file=sys.stderr)
        sys.exit(1)

    # ── Save report ───────────────────────────────────────────────────────────
    try:
        md_path, docx_path = save_report(your_name, analysis)
        print(f"\n✓ Markdown : {md_path}")
        print(f"✓ Word doc : {docx_path}")

        # Print priority checks from verification
        verification = analysis.get("verification", {})
        checks = verification.get("priority_checks", [])
        confidence = verification.get("overall_confidence", "")
        if checks:
            print(f"\n⚠  Confidence: {confidence.upper()} — verify before using:")
            for i, check in enumerate(checks, 1):
                print(f"   {i}. {check}")
    except Exception as e:
        print(f"\n✗ Failed to save report: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
