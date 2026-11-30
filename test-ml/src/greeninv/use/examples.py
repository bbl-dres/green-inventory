"""The examples in out/: real sites of the BBL, estimated by the tool.

    python -m greeninv.use.examples

The sites are taken from the building documentation the BBL publishes
(https://www.bbl.admin.ch/de/bautendokumentationen) and chosen to differ in what the
ground is like and in where they lie.  Each is located by its address through the
federal search service; the parcel under that point is estimated.  Writes
out/<EGRID>/ for each site and the overview out/README.md.

A site often lies on several parcels: only the one under the address is shown.  Where a
parcel is surveyed, the tool estimates it with a table learned without its Standort, so
estimate and survey can be compared: which kinds of ground are maintained is then read
from the survey.
"""

from __future__ import annotations

import sys

from greeninv.core.config import OUT, save_text, utf8_output
from greeninv.data.geoadmin import ParcelError, ServiceError, address_point, egrid_at
from greeninv.use.cli import write
from greeninv.use.estimate import estimate
from greeninv.use.estimate import thousands as m2
from greeninv.use.preview import PREVIEW

SITES = [
    # name of the site, what the ground is like, address
    ('Bern, Parlamentsgebäude', 'inner city: building, terrace, paving', 'Bundesplatz 3, 3011 Bern'),
    ('Bern, Beatrice-von-Wattenwyl-Haus', 'terraced historic garden in the old town', 'Junkerngasse 59, 3011 Bern'),
    (
        'Bern, Verwaltungszentrum Guisanplatz',
        'large office complex, mostly built over and paved',
        'Guisanplatz 1, 3014 Bern',
    ),
    ('Ittigen, Verwaltungszentrum UVEK', 'modern office campus at a forest edge', 'Mühlestrasse 2, 3063 Ittigen'),
    ('Kehrsatz, Landsitz Lohn', 'country estate: park, old trees, meadows', 'Lohnweg 2c, 3122 Kehrsatz'),
    ('Zürich, Landesmuseum', 'museum between station and city park', 'Museumstrasse 2, 8001 Zürich'),
    (
        'Zürich-Affoltern, Agroscope Reckenholz',
        'research station: trial fields, greenhouses',
        'Reckenholzstrasse 191, 8046 Zürich',
    ),
    ('Winterthur, Sammlung «Am Römerholz»', 'villa with garden and woodland', 'Haldenstrasse 95, 8400 Winterthur'),
    ('Magglingen, Bundesamt für Sport', 'sports buildings in the Jura forest', 'Hauptstrasse 247, 2532 Magglingen'),
    (
        'Prangins, Château de Prangins',
        'castle with kitchen garden and park',
        'Avenue du Général-Guiguer 3, 1197 Prangins',
    ),
    ('Tenero, Centro sportivo nazionale', 'sports fields on the lake', 'Via Brere 10, 6598 Tenero'),
]

# The text of out/README.md above its table.
INTRO = f"""# Examples

Real sites of the BBL, estimated by the tool from public layers alone. Written by
`python -m greeninv.use.examples`; do not edit by hand.

The sites come from the [building documentation](https://www.bbl.admin.ch/de/bautendokumentationen)
the BBL publishes and were chosen to differ: dense inner city, historic garden, country
estate, office campus, research farm, sports grounds, forest; Bern, Zürich, the Jura,
Vaud and Ticino. Each was located by its address through the federal search service; the
parcel under that point is the one shown. A site often lies on several parcels, and
whether the whole parcel is federal ground was not checked.

**How to read it.** A survey records the ground someone is responsible for maintaining.
The **green ground** — garden, lawn — almost always is, so its column needs no further
knowledge: it is what a survey would record there, typically within 14 %. For **paved
ground, roofs, forest and the farmland no farm declares** it differs from parcel to
parcel, and nobody has said for these; the columns «+ if maintained» give what each would
add. Ground a farm declares it works is left out by itself, and the area under a building
right is stated: on surveyed parcels such ground is almost never in the survey.

Six of the parcels are surveyed. For those the tool reads from the survey of the parcel
which kinds are maintained — as a person would say it — and estimates with a table that
has not seen their Standort; «estimated» then stands beside «surveyed». For the others
«estimated» is the green ground alone. Where a parcel holds more of a kind of ground
than any surveyed parcel had maintained, the overview says «beyond what the table has
seen»: there often only a part is maintained, and the figure counts all of it. The
measured errors:
[RESULTS-2.md](../docs/RESULTS-2.md).

**Two vocabularies.** The preview image and the polygons of the draft show the *input*:
outlines and classes of the Habitat Map of Switzerland — «Garten», «Versiegelt /
Verkehr», «Wald». They are not classes of the BBL standard. The *output* is in the BBL's
own classes: `estimate.json` gives m² per category and per care profile, and every
polygon of the draft carries the shares of the BBL categories and profiles a survey
records on such ground. Per parcel the profile figures are not reliable; the file says so.

Each folder holds `estimate.json`, `draft.geojson` and `{PREVIEW}`; the
[README](../README.md#use) says what is in them.
"""


def row(site: str, kind: str, s: dict) -> str:
    """The line of a site in the table of out/README.md, from its estimate.json (`s`)."""
    p, pl, est, sv = s['parcel'], s['public_layers'], s['estimate'], s.get('surveyed')
    kinds = est['if_maintained']
    adds = lambda k: m2(kinds[k]['inventory_m2']['value']) if k in kinds else '–'
    stated = s['responsibility']['source'] != 'not stated'
    yes = ', '.join(k for k, v in s['responsibility']['maintained'].items() if v) or 'none'
    aside = (
        '<br>'.join(
            f'{m2(pl[key])} m² {what}'
            for key, what in (
                ('declared_by_a_farm_m2', 'declared by a farm'),
                ('under_a_building_right_m2', 'under a building right'),
            )
            if pl[key] >= 0.5
        )
        or '–'
    )
    beyond = [k for k, v in kinds.items() if v['beyond_what_the_table_has_seen']]
    if beyond or len(s['warnings']) > len(beyond):
        note = 'beyond what the table has seen' + (': ' + ', '.join(beyond) if beyond else ': size of the parcel')
        aside = note if aside == '–' else f'{aside}<br>{note}'
    e = s['egrid']
    return (
        f'| [{site}]({e}/{PREVIEW})<br>{kind} | {p["municipality"]} {p["number"]}, {p["canton"]}<br>[`{e}`]({e}/) '
        f'| {m2(p["area_m2"])} | {adds("green")} | {adds("paved")} | {adds("roofs")} | {adds("forest")} | {adds("farmland")} | {aside} '
        f'| {yes if stated else "not stated"} | {m2(est["inventory_total_m2"]["value"])} '
        f'| {m2(sv["inventory_total_m2"]) if sv else "–"} |'
    )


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
        print(
            f'{site:42s} {egrid}  {hit[2]:45s} {m2(s["parcel"]["area_m2"]):>8s} m²  '
            f'estimated {m2(s["estimate"]["inventory_total_m2"]["value"]):>7s}  '
            f'surveyed {m2(sv["inventory_total_m2"]) if sv else "—":>7s}'
        )

    head = (
        '| Site | Parcel | Area m² | Green ground: inventory m² | + if paved ground is maintained | + if roofs are '
        '| + if forest is | + if farmland no farm declares is | Left out or noted | Maintained beside the green ground | Estimated m² | Surveyed m² |\n'
        '|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|'
    )
    credits = (
        'Aerial images © swisstopo. Habitat map: WSL / BAFU. Parcels and building rights: Amtliche Vermessung. '
        'Farm use: cantons / BLW.'
    )
    save_text(OUT / 'README.md', f'{INTRO}\n{head}\n' + '\n'.join(rows) + f'\n\n{credits}\n')
    print(f'\n{len(rows)} sites written to {OUT}')
    if failed:
        sys.exit(f'failed: {", ".join(failed)}')


if __name__ == '__main__':
    main()
