"""The command line of the tool, and the files it writes.

    python -m greeninv CH838380456807                             # green ground only
    python -m greeninv CH838380456807 --maintained paved roofs    # and what else is maintained
    python -m greeninv CH838380456807 --no-preview
    python -m greeninv CH838380456807 CH385599917023 --out runs   # several parcels, into another folder

Writes to out/<EGRID>/, or to <DIR>/<EGRID>/ with --out DIR:
    estimate.json   m² per inventory category and number of trees, each with the error
                    measured on the surveyed Standorte; the same per kind of ground  (estimate.py)
    draft.geojson   the parcel, its public polygons, shrubs and trees (WGS 84)       (draft.py)
    preview.jpg     the same over the aerial image, with a legend                    (preview.py)
Needs the network for a parcel it has not seen before, and once for its preview.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

import requests

from greeninv.core.config import (
    OUT,
    save_bytes,
    save_text,
    utf8_output,
)
from greeninv.core.table import (
    VocabularyError,
)
from greeninv.data.geoadmin import ParcelError, ServiceError
from greeninv.use.draft import draft_geojson
from greeninv.use.estimate import KIND_LABEL, TOOL_ASKS, Estimate, MissingModel, estimate, thousands
from greeninv.use.preview import PREVIEW, preview


# ── Files and command line ──────────────────────────────────────────────────
def write(e: Estimate, with_preview: bool = True, folder: Path | None = None) -> Path:
    """The three files of an estimate in <folder>/<EGRID>/ (out/ unless another is
    named); returns the folder of the parcel.  Each file is written whole or not at
    all.  A preview of an earlier run does not stay beside a new estimate: where none
    can be drawn, there is none."""
    out = (folder or OUT) / e.summary['egrid']
    save_text(out / 'estimate.json', json.dumps(e.summary, ensure_ascii=False, indent=1))
    save_text(out / 'draft.geojson', json.dumps(draft_geojson(e), ensure_ascii=False))
    (out / PREVIEW).unlink(missing_ok=True)
    if with_preview:
        try:  # JPEG: a tenth of the size of a PNG of an aerial image
            buffer = io.BytesIO()
            preview(e).save(buffer, 'JPEG', quality=88, subsampling=0, optimize=True)
            save_bytes(out / PREVIEW, buffer.getvalue())
        except (requests.RequestException, OSError, ValueError) as err:
            print(f'(no preview: {type(err).__name__})')
    return out


def report(summary: dict) -> None:
    """Print an estimate: the public layers of the parcel, what each kind of ground would
    add if it is maintained, then the figures with their typical error and range and —
    for a surveyed parcel — what the survey recorded."""
    p, pl, est, resp = summary['parcel'], summary['public_layers'], summary['estimate'], summary['responsibility']
    surveyed = summary.get('surveyed')
    m2 = thousands  # a short name: it formats every figure below

    def line(label, fig, unit, was=None):
        """One figure (a dict as from _figure); `was` is the surveyed value, if any."""
        s = f'  {label:30s}{m2(fig["value"]):>9s} {unit:2s}'
        if fig['typical_error'] is not None:
            s += f'  typical error {100 * fig["typical_error"]:3.0f} %'
        if fig['range']:
            s += f'  middle half {m2(fig["range"][0])}–{m2(fig["range"][1])}'
        if was is not None:
            s += f'  | surveyed {m2(was)}'
        print(s)

    print(f'\n{summary["egrid"]}  ·  {p["municipality"]} {p["number"]}  ·  {m2(p["area_m2"])} m²')
    print('\nPublic layers — the input, in the words of the habitat map (not classes of the BBL standard)')
    for k, v in sorted(pl['ground_m2'].items(), key=lambda kv: -kv[1]):
        if v >= 0.5:
            print(f'  {k:24s}{m2(v):>10s} m²')
    print(
        f'  {"unter Gebüsch":24s}{m2(pl["under_shrubs_m2"]):>10s} m²\n  {"unter Baumkronen":24s}{m2(pl["under_tree_crowns_m2"]):>10s} m²'
        f'\n  {"Bäume":24s}{pl["trees"]:>10d}'
    )
    if pl['ground_layer_coverage'] < 0.98:
        print(
            f'  (the habitat map covers {100 * pl["ground_layer_coverage"]:.0f} % of the parcel; the rest counts as «Übriges»)'
        )
    if pl['declared_by_a_farm_m2'] >= 0.5:
        print(f'  {m2(pl["declared_by_a_farm_m2"])} m² are declared by a farm: left out, a farmer works them')
    if pl['under_a_building_right_m2'] >= 0.5:
        print(
            f'  {m2(pl["under_a_building_right_m2"])} m² lie under a building right: on surveyed parcels such ground is hardly ever '
            'in the survey. Not left out here.'
        )

    print('\nWhat a survey records on each kind of ground, where someone maintains it')
    for kind, k in est['if_maintained'].items():
        state = 'counted' if k['counted_as_maintained'] else 'NOT counted'
        line(f'{KIND_LABEL[kind]} ({m2(k["public_m2"])} m²)', k['inventory_m2'], 'm²')
        print(
            f'      {state}; error measured on {k["measured_on_parcels"]} parcels: '
            + ', '.join(f'{c} {m2(v)}' for c, v in sorted(k['categories_m2'].items(), key=lambda cv: -cv[1]))
        )

    asked = ', '.join(KIND_LABEL[k] for k, yes in resp['maintained'].items() if yes) or 'none of them'
    print(f'\nEstimate.  Maintained beside the green ground — {resp["source"]}: {asked}')
    for c, fig in est['categories_m2'].items():
        line(c, fig, 'm²', surveyed and surveyed['categories_m2'][c])
        for name, pfig in sorted(est['profiles_m2'].get(c, {}).items(), key=lambda kv: -kv[1]['value']):
            err = '' if pfig['typical_error'] is None else f'  typical error {100 * pfig["typical_error"]:3.0f} %'
            was = f'  | surveyed {m2(surveyed["profiles_m2"].get(name, 0.0))}' if surveyed else ''
            print(f'      {name[:46]:46s}{m2(pfig["value"]):>9s} m²{err}{was}')
    line('Inventar gesamt', est['inventory_total_m2'], 'm²', surveyed and surveyed['inventory_total_m2'])
    line('Bäume', est['trees'], '', surveyed and surveyed['trees'])
    if resp['source'] == 'not stated':
        left = [KIND_LABEL[k] for k, v in est['if_maintained'].items() if not v['counted_as_maintained']]
        if left:
            print(
                f'\n  Not in this total: {", ".join(left)}. Whether they are maintained has to be said: '
                f'--maintained {" ".join(k for k, v in est["if_maintained"].items() if not v["counted_as_maintained"])}'
            )
    else:
        print('\n  The errors hold where the answers are right; the test took them from the survey itself.')
    if surveyed:
        print(f'  {surveyed["note"]}')
    for w in summary['warnings']:
        print(f'  ! {w}')


def main() -> None:
    utf8_output()
    ap = argparse.ArgumentParser(description='Estimate the green-space inventory of a parcel from public layers.')
    ap.add_argument('egrid', nargs='+', help='EGRID of the parcel, e.g. CH838380456807; several for a batch')
    ap.add_argument(
        '--maintained',
        nargs='*',
        choices=TOOL_ASKS,
        metavar='KIND',
        help=f'the kinds of ground that are maintained on this parcel beside the green ground: any of {", ".join(TOOL_ASKS)}; '
        'alone, for none of them. Without it only the green ground is counted — or, on a surveyed parcel, '
        'the answers are read from the survey',
    )
    ap.add_argument('--no-preview', action='store_true', help=f'do not fetch the aerial image and draw {PREVIEW}')
    ap.add_argument(
        '--out', type=Path, metavar='DIR', help='folder the results go to, one sub-folder per EGRID (default: out/)'
    )
    args = ap.parse_args()
    failed = []  # one process for all parcels: the table is read once, connections are kept
    for egrid in dict.fromkeys(e.strip().upper() for e in args.egrid):
        try:
            e = estimate(egrid, args.maintained)
        except (MissingModel, VocabularyError) as err:
            sys.exit(str(err))  # no parcel can be estimated
        except (ParcelError, ServiceError) as err:
            failed.append(f'{egrid}: {err}')
            print(f'\n{failed[-1]}', file=sys.stderr)
            continue
        out = write(e, with_preview=not args.no_preview, folder=args.out)
        report(e.summary)
        print(f'\nwritten to {out}')
    if failed:
        sys.exit(f'\n{len(failed)} of {len(args.egrid)} parcels without an estimate:\n  ' + '\n  '.join(failed))


if __name__ == '__main__':
    main()
