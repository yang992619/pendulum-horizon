"""Plot only the released aggregate contrasts, all on the same time scale."""

import csv

from torque.audit import DATA, ROOT, check

LABELS = (
    "Initial fit",
    "Matched training",
    "Prefix, fixed starts",
    "Prefix, new screen",
    "Zero reference",
    "Rescaled, initial",
    "Rescaled, trained",
    "Drawing refit",
)


def chart():
    with DATA.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    check(rows)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 590" role="img">',
        "<title>Torque target minus each alternative, in seconds</title>",
        (
            "<desc>All eight conditional intervals are positive against FIR. "
            "All eight contain zero against direct integration.</desc>"
        ),
        '<rect width="1100" height="590" rx="16" fill="#f7f9fc"/>',
        '<g font-family="Arial,Helvetica,sans-serif">',
    ]
    teal, rust = "#00645d", "#ae481b"

    def text(x, y, s, sz=17, c="#243852", bold=400, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{c}" font-size="{sz}" '
            f'font-weight="{bold}" text-anchor="{anchor}">{s}</text>'
        )

    def scale(value):
        return round(396 + 620 * float(value), 3)

    text(32, 46, "Same torque target, two different comparisons", 29, "#162338", 700)
    text(32, 81, "●   Torque − video differentiation", 18, teal, 700)
    text(380, 81, "◆   Torque − direct integration", 18, rust, 700)
    text(1060, 81, "Conditional 95% intervals", 16, anchor="end")
    for i in (0, 2, 4, 6):
        out.append(
            f'<rect x="22" y="{130 + i * 51}" width="1056" height="51" fill="#eaf0f5"/>'
        )
    for i in (-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1):
        x = scale(i)
        color = "#485c74" if i == 0 else "#cbd4df"
        out.append(f'<path d="M{x} 126V538" stroke="{color}" stroke-width="1.6"/>')
        text(x, 117, "0" if i == 0 else f"{i:+.1f}", 16, anchor="middle")
    for i, (row, label) in enumerate(zip(rows, LABELS)):
        y = 156 + 51 * i
        text(32, y + 6, label, 18, bold=700 if i == 1 else 400)
        for marker, col, offset, key, prefix in (
            ("circle", teal, -7, "gain_s", ""),
            ("diamond", rust, 7, "versus_direct_s", "direct_"),
        ):
            yy = y + offset
            lo, hi = scale(row[prefix + "lo_s"]), scale(row[prefix + "hi_s"])
            x = scale(row[key])
            out.append(
                f'<path d="M{lo} {yy}H{hi} M{lo} {yy - 5}v10 M{hi} {yy - 5}v10" stroke="{col}" stroke-width="2.4"/>'
            )
            if marker == "circle":
                out.append(f'<circle cx="{x}" cy="{yy}" r="5.5" fill="{col}"/>')
            else:
                out.append(
                    f'<path d="M{x} {yy - 6.5}l6.5 6.5 -6.5 6.5 -6.5 -6.5Z" fill="{col}"/>'
                )
    text(
        32,
        570,
        "Paired change in mean time to first angular error above 10° (s). Positive values favor the torque target.",
        17,
    )
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    (ROOT / "contrasts.svg").write_text(chart(), encoding="utf-8")
