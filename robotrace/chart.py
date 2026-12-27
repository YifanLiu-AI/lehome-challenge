"""Draw a portable SVG from the exact same comparison used for Markdown."""

from html import escape


def caption(text, width):
    text = " ".join(text.split())
    short = text if len(text) <= width else text[: width - 1] + "…"
    return escape(short)


def render(result):
    a, b = (caption(s, 26) for s in result["policies"])
    aliases = {"act": "ACT", "dp": "Diffusion Policy", "smolvla": "SmolVLA"}
    a, b = aliases.get(a, a), aliases.get(b, b)
    breakdown = result.get("garments", [])
    rows = [
        {
            "name": "All garments",
            "attempts": result["episodes"],
            "successes": result["successes"],
        },
        *breakdown,
    ]
    tag = "SYNTHETIC EXAMPLE" if result["synthetic"] else "SIMULATION"
    height = 182 + 90 * len(rows)
    change = result["right_minus_left_pp"]
    warning = (
        " · Different code revisions" if result["different_code_revisions"] else ""
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="940" height="{height}" viewBox="0 0 940 {height}" role="img">',
        f"<title>{a} and {b} on the same garments. {tag}</title>",
        f'<rect width="940" height="{height}" rx="22" fill="#f4f6f7"/>',
        '<g font-family="system-ui, sans-serif" fill="#152a38">',
        f'<text x="36" y="41" font-size="14" font-weight="650" letter-spacing="2">{tag}   /   LEHOME</text>',
        '<text x="36" y="86" font-size="31" font-weight="700">Successful folds</text>',
        f'<text x="900" y="84" text-anchor="end" font-size="25" font-weight="700">{change:+g} percentage points</text>',
        f'<text x="36" y="{height - 22}" font-size="14">Difference in successful folds per row · Second policy minus first{warning}</text>',
    ]
    for name, x, color in [(a, 260, "#3064b0"), (b, 555, "#0c7d69")]:
        svg.append(
            f'<text x="{x}" y="127" font-size="17" font-weight="650" fill="{color}" textLength="{min(242, len(name) * 10)}" lengthAdjust="spacingAndGlyphs">{name}</text>'
        )
    svg.append('<text x="900" y="127" text-anchor="end" font-size="16">Change</text>')
    for i, row in enumerate(rows):
        y = 145 + 90 * i
        label = caption(row["name"], 21)
        n = row["attempts"]
        gain = row["successes"][1] - row["successes"][0]
        svg.append(f'<path d="M36 {y}H902" stroke="#d0dadf"/>')
        svg.append(
            f'<text x="36" y="{y + 48}" font-size="17" font-weight="600">{label}</text>'
        )
        svg.append(
            f'<text x="900" y="{y + 49}" font-size="21" font-weight="650" text-anchor="end">{gain:+d}</text>'
        )
        for count, x, color in zip(
            row["successes"], (260, 555), ("#3064b0", "#0c7d69"), strict=True
        ):
            svg.extend(
                [
                    f'<text x="{x}" y="{y + 33}" font-size="16">{count}/{n} · {count / n:.0%}</text>',
                    f'<rect x="{x}" y="{y + 45}" width="212" height="14" rx="4" fill="#dee6eb"/>',
                    f'<rect x="{x}" y="{y + 45}" width="{212 * count / n:.2f}" height="14" rx="4" fill="{color}"/>',
                ]
            )
    return "\n".join([*svg, "</g>", "</svg>"])
