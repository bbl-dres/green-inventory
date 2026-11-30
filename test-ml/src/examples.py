"""The examples in out/: real sites of the BBL, estimated by the tool.

    python src/examples.py

The sites are taken from the building documentation the BBL publishes
(https://www.bbl.admin.ch/de/bautendokumentationen) and chosen to differ in what the
ground is like and in where they lie.  Each is located by its address through the
federal search service; the parcel under that point is estimated.  Writes
out/<EGRID>/ for each site and the overview out/README.md.

A site often lies on several parcels: only the one under the address is shown.  Where a
parcel is surveyed, the tool estimates it with a table learned without its Standort, so
estimate and survey can be compared.
"""
from __future__ import annotations

import sys

from config import OUT, utf8_output
from estimate import PREVIEW, estimate, thousands as m2, write
from geoadmin import ParcelError, ServiceError, address_point, egrid_at

SITES = [
    # name of the site, what the ground is like, address
    ('Bern, Parlamentsgebäude', 'inner city: building, terrace, paving', 'Bundesplatz 3, 3011 Bern'),
    ('Bern, Beatrice-von-Wattenwyl-Haus', 'terraced historic garden in the old town', 'Junkerngasse 59, 3011 Bern'),
    ('Bern, Verwaltungszentrum Guisanplatz', 'large office complex, mostly built over and paved', 'Guisanplatz 1, 3014 Bern'),
    ('Ittigen, Verwaltungszentrum UVEK', 'modern office campus at a forest edge', 'Mühlestrasse 2, 3063 Ittigen'),
    ('Kehrsatz, Landsitz Lohn', 'country estate: park, old trees, meadows', 'Lohnweg 2c, 3122 Kehrsatz'),
    ('Zürich, Landesmuseum', 'museum between station and city park', 'Museumstrasse 2, 8001 Zürich'),
    ('Zürich-Affoltern, Agroscope Reckenholz', 'research station: trial fields, greenhouses', 'Reckenholzstrasse 191, 8046 Zürich'),
    ('Winterthur, Sammlung «Am Römerholz»', 'villa with garden and woodland', 'Haldenstrasse 95, 8400 Winterthur'),
    ('Magglingen, Bundesamt für Sport', 'sports buildings in the Jura forest', 'Hauptstrasse 247, 2532 Magglingen'),
    ('Prangins, Château de Prangins', 'castle with kitchen garden and park', 'Avenue du Général-Guiguer 3, 1197 Prangins'),
    ('Tenero, Centro sportivo nazionale', 'sports fields on the lake', 'Via Brere 10, 6598 Tenero'),
]

# The text of out/README.md above its table.
INTRO = f"""# Examples

Real sites of the BBL, estimated by the tool from public layers alone. Written by
`python src/examples.py`; do not edit by hand.

The sites come from the [building documentation](https://www.bbl.admin.ch/de/bautendokumentationen)
the BBL publishes and were chosen to differ: dense inner city, historic garden, country
estate, office campus, research farm, sports grounds, forest; Bern, Zürich, the Jura,
Vaud and Ticino. Each was located by its address through the federal search service; the
parcel under that point is the one shown. A site often lies on several parcels, and
whether the whole parcel is federal ground was not checked.

**How to read it.** «Estimated» is what the tool expects a field survey to record;
«surveyed» is what the survey did record, where there is one. A surveyed parcel is
estimated with a table learned without its own Standort, so the two columns are a fair
comparison. No figure passed the limits of [PLAN.md](../docs/PLAN.md): for a single
parcel the typical error is about half ([RESULTS.md](../docs/RESULTS.md)). The gaps
below show why — the public layers do not know how much of a parcel the Bundesgärtnerei
looks after.

Each folder holds `estimate.json`, `draft.geojson` and `{PREVIEW}`; the
[README](../README.md#use) says what is in them.
"""


def row(site: str, kind: str, s: dict) -> str:
    """The line of a site in the table of out/README.md, from its estimate.json (`s`)."""
    p, pl, est, sv = s['parcel'], s['public_layers'], s['estimate'], s.get('surveyed')
    ground = sorted(pl['ground_m2'].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in ground) or 1.0
    mix = ', '.join(f'{k} {100 * v / total:.0f} %' for k, v in ground[:3] if v / total >= 0.05)
    e = s['egrid']
    return (f'| [{site}]({e}/{PREVIEW}) | {kind} | {p["municipality"]} {p["number"]}, {p["canton"]}<br>[`{e}`]({e}/) '
            f'| {m2(p["area_m2"])} | {mix} | {m2(est["inventory_total_m2"]["value"])} '
            f'| {m2(sv["inventory_total_m2"]) if sv else "—"} | {est["trees"]["value"]:.0f} | {sv["trees"] if sv else "—"} |')


def main() -> None:
    utf8_output()
    rows, failed = [], []
    for site, kind, address in SITES:
        try:
            hit = address_point(address)
            egrid = hit and egrid_at(hit[0], hit[1])
            if not egrid:
                raise ParcelError('no address or no parcel found')
            e = estimate(egrid)
        except (ParcelError, ServiceError) as err:
            failed.append(site)
            print(f'{site}: {err}')
            continue
        write(e)
        s = e.summary
        rows.append(row(site, kind, s))
        sv = s.get('surveyed')
        print(f'{site:42s} {egrid}  {hit[2]:45s} {m2(s["parcel"]["area_m2"]):>8s} m²  '
              f'estimated {m2(s["estimate"]["inventory_total_m2"]["value"]):>7s}  '
              f'surveyed {m2(sv["inventory_total_m2"]) if sv else "—":>7s}')

    head = ('| Site | Ground | Parcel | Area m² | Public layers | Inventory m², estimated | surveyed '
            '| Trees, estimated | surveyed |\n|---|---|---|---:|---|---:|---:|---:|---:|')
    (OUT / 'README.md').write_text(INTRO + '\n' + head + '\n' + '\n'.join(rows) +
                                   '\n\nAerial images © swisstopo. Habitat map: WSL / BAFU. Parcels: Amtliche Vermessung.\n',
                                   encoding='utf-8', newline='\n')
    print(f'\n{len(rows)} sites written to {OUT}')
    if failed:
        sys.exit(f'failed: {", ".join(failed)}')


if __name__ == '__main__':
    main()
