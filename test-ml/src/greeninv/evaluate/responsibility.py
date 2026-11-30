"""Test hypothesis 2 (docs/PLAN.md): what a survey records is what the ground is, times
whether someone is responsible for maintaining it.

    python -m greeninv.evaluate.responsibility

Reads model/crosstabs.json (no network needed) and writes
model/evaluation_responsibility.json.  The same leave-out test as evaluate/leave_out.py, with
three estimates:
    no answers         the table of hypothesis 1: every kind of ground at its average
    answers            four yes/no answers per unit — are the paved areas maintained, the
                       roofs, the forest, the farmland — read from the unit's own survey
    farm use declared  three answers; the fourth is replaced by a public layer: ground a
                       farm declares is not maintained, all other farmland is
    declared left out  four answers on the ground no farm declares; what a farm declares
                       is left out

The hypothesis was written with the Standort as the unit of the answers, and is judged
that way.  The tool works per parcel — the EGRID of the cadastre is its unit — so the
test is reported per parcel as well (`by_parcel`): answers read from the survey of each
parcel, shares learned on the parcels of the other Standorte, one score per parcel.
Those are the errors use/estimate.py states.
"""

from __future__ import annotations

import json

import numpy as np

from greeninv.core.config import (
    AGGLOMERATION,
    ANSWER_THRESHOLD,
    FARM_USE_WITHIN,
    LEAVE_OUT_DECLARED_FARM_LAND,
    MODEL,
    PERIODS,
    save_text,
    utf8_output,
)
from greeninv.core.model import LIMIT_SUM, LIMIT_TYPICAL, leave_out_units
from greeninv.core.table import (
    ASKED,
    CATEGORIES,
    COLUMNS,
    KINDS,
    answers_from,
    check_vocabulary,
    kind_rows,
    maintained,
    profile_shares,
    profile_table,
    shares_from,
    shares_where_maintained,
    sum_tables,
)
from greeninv.evaluate.leave_out import bootstrap_95, errors, passes, ratios

VEGETATION = ['Rasen', 'Wiesen', 'Rabatten', 'Hecken', 'Gehölzflächen']
PAVED_AND_ROOFS = ['Beläge', 'Spezielle Bepflanzungsformen']
# What is scored: a name and the categories whose m² are added up for it.  The first
# three are the targets of the hypothesis.
TARGETS = {
    'Inventar gesamt': CATEGORIES,
    'Vegetation': VEGETATION,
    'Beläge und Dächer': PAVED_AND_ROOFS,
    **{c: [c] for c in CATEGORIES},
}
JUDGED = ['Inventar gesamt', 'Vegetation', 'Beläge und Dächer']
ESTIMATES = ['no answers', 'answers', 'farm use declared', 'declared left out']
TOOL_ESTIMATE = (
    'declared left out' if LEAVE_OUT_DECLARED_FARM_LAND else 'answers'
)  # what use/estimate.py does, per parcel
OTHER_THRESHOLDS = [0.10, 0.50]  # the answers read at other thresholds, to see how much hangs on 25 %


def unit_tables(recs: list[dict], threshold: float = ANSWER_THRESHOLD) -> list[dict]:
    """Per leave-out unit: its table, the part of it a farm declares, its four answers,
    and what it is filed under (region, year of survey)."""
    out = []
    for unit in leave_out_units(recs):
        tab = sum_tables(unit)
        largest = max(unit, key=lambda r: r['area_m2'])
        out.append(
            {
                'standorte': sorted({s for r in unit for s in r['sites']}),
                'parcels': len(unit),
                'tab': tab,
                'farmed': sum_tables(unit, 'farmed'),
                'answers': answers_from(tab, threshold),
                'in_agglomeration': all(r['municipality'] in AGGLOMERATION for r in unit),
                'year': largest.get('year'),
            }
        )
    return out


def what_is_known(unit: dict, variant: str, threshold: float = ANSWER_THRESHOLD) -> tuple[np.ndarray, dict]:
    """The ground of a unit that can be maintained at all, and the answers for it, under
    the estimate named by `variant`: with 'answers' all its ground and its four answers;
    otherwise without the ground a farm declares — and the rest of the farmland counted as
    maintained ('farm use declared') or asked like the other kinds ('declared left out')."""
    if variant == 'answers':
        return unit['tab'], unit['answers']
    ground = unit['tab'] - unit['farmed']
    answers = answers_from(ground, threshold)
    return ground, ({**answers, 'farmland': True} if variant == 'farm use declared' else answers)


def leave_out(units: list[dict], variant: str, threshold: float = ANSWER_THRESHOLD) -> tuple[np.ndarray, dict]:
    """Every unit estimated with shares learned on the others, under the estimate named
    by `variant` (see what_is_known).  Returns the estimates (units × columns of COLUMNS)
    and, per kind of ground, the m² recorded on it and estimated for it on the units
    where it is maintained: {kind: (true, est)}."""
    always = ('farmland',) if variant == 'farm use declared' else ()
    known = [what_is_known(u, variant, threshold) for u in units]
    est, kinds = [], {k: ([], []) for k in KINDS[:-1]}  # a river is never maintained
    for i in range(len(units)):
        shares = shares_where_maintained([g for j, (g, _) in enumerate(known) if j != i], always, threshold)
        ground, answers = known[i]
        classes = ground.sum(axis=1)  # m² per public class
        est.append((classes * maintained(answers)) @ shares)
        for kind, (true_k, est_k) in kinds.items():
            rows = kind_rows(kind)
            if (kind == 'green' or answers[kind]) and classes[rows].sum() > 0:
                true_k.append(float(ground[rows][:, 1:].sum()))
                est_k.append(float((classes[rows] @ shares[rows])[1:].sum()))
    return np.array(est), {k: (np.array(t), np.array(e)) for k, (t, e) in kinds.items()}


def leave_out_parcels(recs: list[dict], profiles: list | None = None) -> dict:
    """The test per parcel, as the tool works: every parcel estimated from its own
    answers, with shares learned on the parcels of the other units (a parcel is never
    estimated with a table that saw its Standort).  The content of `by_parcel`."""
    units = leave_out_units(recs)
    unit_of = {id(r): i for i, u in enumerate(units) for r in u}
    full = [sum_tables([r]) for r in recs]  # all ground of a parcel
    ground = [t - sum_tables([r], 'farmed') for t, r in zip(full, recs)] if LEAVE_OUT_DECLARED_FARM_LAND else full
    est = {'no answers': [None] * len(recs), 'answers': [None] * len(recs)}
    kinds = {k: ([], []) for k in KINDS[:-1]}
    # Per care profile: the table of every parcel (classes × profiles), and its estimate.
    profiles = profiles or []
    category_of = [CATEGORIES.index(c) for _, c in profiles]
    by_profile = [profile_table([r], len(profiles)) for r in recs]
    est_profiles = np.zeros((len(recs), len(profiles)))
    for i in range(len(units)):
        others = [j for j, r in enumerate(recs) if unit_of[id(r)] != i]
        plain = shares_from(np.sum([full[j] for j in others], axis=0))
        shares = shares_where_maintained([ground[j] for j in others])
        within = profile_shares(np.sum([by_profile[j] for j in others], axis=0), category_of) if profiles else None
        for j, r in enumerate(recs):
            if unit_of[id(r)] != i:
                continue
            answers, classes = answers_from(ground[j]), ground[j].sum(axis=1)
            est['no answers'][j] = full[j].sum(axis=1) @ plain
            est['answers'][j] = (classes * maintained(answers)) @ shares
            if profiles:  # every category estimated on a class, divided into its profiles there
                counted = (classes * maintained(answers))[:, None] * shares[:, 1:]
                est_profiles[j] = (counted[:, category_of] * within).sum(axis=0)
            for kind, (true_k, est_k) in kinds.items():
                rows = kind_rows(kind)
                if (kind == 'green' or answers[kind]) and classes[rows].sum() > 0:
                    true_k.append(float(ground[j][rows][:, 1:].sum()))
                    est_k.append(float((classes[rows] @ shares[rows])[1:].sum()))
    true = np.array([t.sum(axis=0) for t in full])  # parcels × columns, surveyed
    est = {name: np.array(v) for name, v in est.items()}
    out = {
        'parcels': len(recs),
        'parcels_answering_yes': {k: sum(answers_from(g)[k] for g in ground) for k in ASKED},
        'targets': {},
        'kinds': {},
    }
    for name, cats in TARGETS.items():
        cols = [COLUMNS.index(c) for c in cats]
        t = true[:, cols].sum(axis=1)
        row = {'surveyed_m2': round(float(t.sum())), **{e: scores(t, v[:, cols].sum(axis=1)) for e, v in est.items()}}
        row['answers']['typical_error_95'] = bootstrap_95(t, est['answers'][:, cols].sum(axis=1))
        row['range'] = ratios(t, est['answers'][:, cols].sum(axis=1))
        row['passes'] = passes(row['answers'], row['no answers'])
        out['targets'][name] = row
    true_profiles = np.array([t.sum(axis=0) for t in by_profile])
    out['profiles'] = {
        name: {
            'category': cat,
            'parcels': int((true_profiles[:, p] > 0).sum()),
            'surveyed_m2': round(float(true_profiles[:, p].sum())),
            **scores(true_profiles[:, p], est_profiles[:, p]),
            'range': ratios(true_profiles[:, p], est_profiles[:, p]),
        }
        for p, (name, cat) in enumerate(profiles)
        if true_profiles[:, p].sum() > 0
    }
    # By size of the parcel: the error of the total does not grow with it.
    area, inventory = np.array([t.sum() for t in full]), slice(1, None)
    sizes = {'under 0.5 ha': area < 5e3, '0.5 to 2 ha': (area >= 5e3) & (area < 2e4), '2 ha and more': area >= 2e4}
    out['by_size'] = {
        label: {
            'parcels': int(k.sum()),
            **scores(true[k][:, inventory].sum(axis=1), est['answers'][k][:, inventory].sum(axis=1)),
        }
        for label, k in sizes.items()
    }
    for kind, (t, e) in kinds.items():
        t, e = np.array(t), np.array(e)
        out['kinds'][kind] = {
            'parcels_maintained': len(t),
            'surveyed_m2': round(float(t.sum())),
            **scores(t, e),
            'range': ratios(t, e),
        }
    return out


def scores(true: np.ndarray, est: np.ndarray) -> dict:
    """Typical error and error of the sum (evaluate.errors), and the error of the
    median unit among those that have any of the target."""
    has = true > 0
    rel = np.abs(est[has] - true[has]) / true[has]
    return {**errors(true, est), 'median_unit': round(float(np.median(rel)), 4) if has.any() else None}


def evaluate(recs: list[dict], profiles: list | None = None) -> dict:
    """The content of model/evaluation_responsibility.json."""
    units = unit_tables(recs)
    true = np.array([u['tab'].sum(axis=0) for u in units])  # units × columns, surveyed
    plain = [
        u['tab'].sum(axis=1) @ shares_from(np.sum([v['tab'] for j, v in enumerate(units) if j != i], axis=0))
        for i, u in enumerate(units)
    ]  # the table of hypothesis 1
    est, kinds = {'no answers': np.array(plain)}, {}
    for name in ESTIMATES[1:]:
        est[name], kinds[name] = leave_out(units, name)
    kinds = kinds[TOOL_ESTIMATE]

    def target(cats: list[str], keep=None, estimates: dict = est) -> dict:
        """The scores of every estimate for a set of categories, over all units or some."""
        cols = [COLUMNS.index(c) for c in cats]
        rows = slice(None) if keep is None else keep
        return {
            name: scores(true[rows][:, cols].sum(axis=1), e[rows][:, cols].sum(axis=1)) for name, e in estimates.items()
        }

    result = {
        'hypothesis': 2,
        'limits': {'sum_error': LIMIT_SUM, 'typical_error': LIMIT_TYPICAL},
        'answer_threshold': ANSWER_THRESHOLD,
        'left_out_units': len(units),
        'tool_estimate': TOOL_ESTIMATE,
        'units_answering_yes': {k: sum(u['answers'][k] for u in units) for k in ASKED},
        'units_with_the_kind': {k: int(sum(u['tab'][kind_rows(k)].sum() > 0 for u in units)) for k in ASKED},
        'targets': {},
    }
    for name, cats in TARGETS.items():
        cols = [COLUMNS.index(c) for c in cats]
        t, e = true[:, cols].sum(axis=1), est[TOOL_ESTIMATE][:, cols].sum(axis=1)
        row = {'surveyed_m2': round(float(t.sum())), **target(cats)}
        row[TOOL_ESTIMATE]['typical_error_95'] = bootstrap_95(t, e)
        row['range'] = ratios(t, e)  # of the tool's estimate
        # The limits of the hypothesis, on the estimate with the four answers: closer than
        # without answers, sum and typical error within the limits.
        row['passes'] = passes(row['answers'], row['no answers'])
        row['tool_passes'] = passes(row[TOOL_ESTIMATE], row['no answers'])
        result['targets'][name] = row

    # Per kind of ground, where it is maintained: what the tool states for «if maintained».
    result['kinds'] = {
        kind: {'units_maintained': len(t), 'surveyed_m2': round(float(t.sum())), **scores(t, e), 'range': ratios(t, e)}
        for kind, (t, e) in kinds.items()
    }

    # The judged targets by region and by period of survey.
    def strata(groups: dict) -> dict:
        return {
            label: {'units': int(keep.sum()), **{name: target(TARGETS[name], keep) for name in JUDGED}}
            for label, keep in groups.items()
            if keep.any()
        }

    inside = np.array([u['in_agglomeration'] for u in units])
    years = np.array([u['year'] or 0 for u in units])
    result['by_region'] = strata({'agglomeration of Bern': inside, 'elsewhere': ~inside})
    result['by_period'] = strata({f'{lo}–{hi}': (years >= lo) & (years <= hi) for lo, hi in PERIODS})

    # How much hangs on reading a «yes» at a quarter: the same with the answers read at other thresholds.
    result['other_thresholds'] = {}
    for th in OTHER_THRESHOLDS:
        other = unit_tables(recs, th)
        e = {'answers': leave_out(other, 'answers', th)[0]}
        result['other_thresholds'][f'{th:.2f}'] = {
            name: target(TARGETS[name], estimates=e)['answers'] for name in JUDGED
        }

    # Declared farm use: how much of the farmland it explains, and whether the rule adopts it.
    tab, farmed = sum_tables(recs), sum_tables(recs, 'farmed')
    farmland = kind_rows('farmland')
    rest = tab[farmland] - farmed[farmland]
    tot, veg = result['targets']['Inventar gesamt'], result['targets']['Vegetation']
    result['farm_use'] = {
        'parcels_with_declared_land': sum(1 for r in recs if r.get('farmed')),
        'declared_m2': round(float(farmed.sum())),
        'declared_recorded_m2': round(float(farmed[:, 1:].sum())),
        'farmland_m2': round(float(tab[farmland].sum())),
        'farmland_declared_m2': round(float(farmed[farmland].sum())),
        'farmland_not_declared_m2': round(float(rest.sum())),
        'farmland_not_declared_recorded_m2': round(float(rest[:, 1:].sum())),
        # the rule of the plan: total and vegetation within FARM_USE_WITHIN of the scores with the answer from the survey
        'rule_adopts': bool(
            all(
                row['farm use declared']['typical_error'] - row['answers']['typical_error'] <= FARM_USE_WITHIN
                for row in (tot, veg)
            )
        ),
        'declared_left_out_by_the_tool': LEAVE_OUT_DECLARED_FARM_LAND,
    }

    # Building rights: ground under one, and how much of it is in the survey.
    right = sum_tables(recs, 'building_right')
    with_right = [r for r in recs if r.get('building_right')]
    rest_of_them = sum_tables(with_right) - right if with_right else np.zeros_like(right)
    result['building_rights'] = {
        'surveyed_parcels': {
            'parcels': len(with_right),
            'under_a_right_m2': round(float(right.sum())),
            'under_a_right_recorded_m2': round(float(right[:, 1:].sum())),
            'rest_of_these_parcels_m2': round(float(rest_of_them.sum())),
            'rest_of_these_parcels_recorded_m2': round(float(rest_of_them[:, 1:].sum())),
        }
    }

    result['by_parcel'] = leave_out_parcels(recs, profiles)

    result['per_unit'] = [
        {
            'standorte': u['standorte'],
            'parcels': u['parcels'],
            'year': u['year'],
            'in_agglomeration': u['in_agglomeration'],
            'answers': u['answers'],
            'parcel_area_m2': round(float(u['tab'].sum())),
            'inventory_surveyed_m2': round(float(true[i, 1:].sum())),
            'inventory_estimated_m2': {name: round(float(est[name][i, 1:].sum())) for name in ESTIMATES},
        }
        for i, u in enumerate(units)
    ]
    return result


def describe_unsurveyed(parcels: list[dict]) -> dict:
    """The federal parcels without any element: how many lie mostly under a building
    right or are mostly declared by a farm, and what kinds of ground the others hold."""
    rights = [p for p in parcels if p['building_right_m2'] >= 0.5 * p['area_m2']]
    farms = [p for p in parcels if p not in rights and p['farmed_m2'] >= 0.5 * p['area_m2']]
    other = [p for p in parcels if p not in rights and p not in farms]
    area = lambda ps: round(sum(p['area_m2'] for p in ps))
    return {
        'parcels': len(parcels),
        'area_m2': area(parcels),
        'under_a_right_m2': round(sum(p['building_right_m2'] for p in parcels)),
        'declared_by_a_farm_m2': round(sum(p['farmed_m2'] for p in parcels)),
        'mostly_under_a_right': {'parcels': len(rights), 'area_m2': area(rights)},
        'mostly_declared_by_a_farm': {'parcels': len(farms), 'area_m2': area(farms)},
        'others': {
            'parcels': len(other),
            'area_m2': area(other),
            'kinds_m2': {k: round(sum(p['kinds_m2'][k] for p in other)) for k in KINDS},
        },
    }


def report(result: dict) -> None:
    """Print the result of `evaluate`."""
    typ = lambda v: '  –' if v is None else f'{100 * v:.0f} %'
    pct = lambda v: '  –' if v is None else f'{100 * v:+.0f} %'
    cell = lambda s: f'{typ(s["typical_error"]):>6s} {pct(s["sum_error"]):>6s} {typ(s["median_unit"]):>6s}'
    rng = lambda r: f'{r["p25"]:.2f}–{r["p75"]:.2f}' if r else '–'
    share = lambda part, whole: f'{100 * part / max(1, whole):.0f} %'
    yes, has = result['units_answering_yes'], result['units_with_the_kind']
    print(
        f'{result["left_out_units"]} units left out in turn.  Answers read from the survey (yes from '
        f'{100 * result["answer_threshold"]:.0f} % recorded): ' + ', '.join(f'{k} {yes[k]} of {has[k]}' for k in ASKED)
    )
    print(
        "per estimate: typical error, error of the sum, error of the median unit; range of the tool's estimate "
        f'({result["tool_estimate"]}): surveyed / estimated, middle half\n'
    )
    print(f'{"":30s}{"surveyed":>10s} | ' + ' | '.join(f'{e:^20s}' for e in ESTIMATES) + ' | holds | range')
    for name, row in result['targets'].items():
        print(
            f'{name:30s}{row["surveyed_m2"] / 1e4:8.2f} ha | '
            + ' | '.join(cell(row[e]) for e in ESTIMATES)
            + f' | {("yes" if row["passes"] else "no") if name in JUDGED else "":5s} | {rng(row["range"])}'
        )
    print('\nwhere a kind of ground is maintained: the m² recorded on it, estimated')
    for kind, k in result['kinds'].items():
        print(
            f'  {kind:9s} {k["units_maintained"]:2d} units  {k["surveyed_m2"] / 1e4:6.2f} ha  typical {typ(k["typical_error"]):>5s}  '
            f'sum {pct(k["sum_error"]):>5s}  median unit {typ(k["median_unit"]):>5s}  range {rng(k["range"])}'
        )
    bp = result['by_parcel']
    print(
        f'\nper parcel, as the tool works ({bp["parcels"]} parcels; answers per parcel: '
        + ', '.join(f'{k} {v}' for k, v in bp['parcels_answering_yes'].items())
        + '): no answers → answers'
    )
    for name in JUDGED:
        row = bp['targets'][name]
        print(
            f'  {name:22s} {cell(row["no answers"])}  →  {cell(row["answers"])}   holds: {"yes" if row["passes"] else "no"}   range {rng(row["range"])}'
        )
    print(
        '  where a kind is maintained on a parcel: '
        + '; '.join(
            f'{kind} {typ(k["typical_error"])} ({k["parcels_maintained"]} parcels)' for kind, k in bp['kinds'].items()
        )
    )
    for title, key in (('by region', 'by_region'), ('by period of survey', 'by_period')):
        print(f'\n{title}: typical error and error of the sum, no answers → answers')
        for label, s in result[key].items():
            print(
                f'  {label:22s} {s["units"]:2d} units  '
                + '  '.join(
                    f'{name}: {typ(s[name]["no answers"]["typical_error"])} {pct(s[name]["no answers"]["sum_error"])} → '
                    f'{typ(s[name]["answers"]["typical_error"])} {pct(s[name]["answers"]["sum_error"])}'
                    for name in JUDGED
                )
            )
    print(
        '\nanswers read at other thresholds: '
        + '; '.join(
            f'yes from {100 * float(th):.0f} %: '
            + ', '.join(f'{name} {typ(s[name]["typical_error"])}' for name in JUDGED)
            for th, s in result['other_thresholds'].items()
        )
    )
    f = result['farm_use']
    print(
        f'\ndeclared farm use: {f["declared_m2"] / 1e4:.1f} ha on {f["parcels_with_declared_land"]} parcels, '
        f'{100 * f["declared_recorded_m2"] / max(1, f["declared_m2"]):.1f} % of it in the survey; it covers '
        f'{share(f["farmland_declared_m2"], f["farmland_m2"])} of the public farmland; of the farmland not declared '
        f'({f["farmland_not_declared_m2"] / 1e4:.1f} ha) {share(f["farmland_not_declared_recorded_m2"], f["farmland_not_declared_m2"])} '
        f'is in the survey.  The rule of the plan adopts it in place of the farmland answer: {"yes" if f["rule_adopts"] else "no"}; '
        f'the tool leaves declared ground out and asks for the rest: {"yes" if f["declared_left_out_by_the_tool"] else "no"}'
    )
    b = result['building_rights']['surveyed_parcels']
    print(
        f'building rights on surveyed parcels: {b["parcels"]} parcels, {b["under_a_right_m2"] / 1e4:.2f} ha under a right, '
        f'{share(b["under_a_right_recorded_m2"], b["under_a_right_m2"])} of it in the survey; the rest of these parcels: '
        f'{share(b["rest_of_these_parcels_recorded_m2"], b["rest_of_these_parcels_m2"])}'
    )
    u = result['building_rights'].get('parcels_without_elements')
    if u:
        r, d, o = u['mostly_under_a_right'], u['mostly_declared_by_a_farm'], u['others']
        print(
            f'federal parcels without any element: {u["parcels"]} with {u["area_m2"] / 1e4:.1f} ha; mostly under a building right: '
            f'{r["parcels"]} ({r["area_m2"] / 1e4:.1f} ha); mostly declared by a farm: {d["parcels"]} ({d["area_m2"] / 1e4:.1f} ha); '
            f'others: {o["parcels"]} ({o["area_m2"] / 1e4:.1f} ha: '
            + ', '.join(f'{k} {v / 1e4:.2f}' for k, v in o['kinds_m2'].items() if v >= 50)
            + ' ha)'
        )


def main() -> None:
    utf8_output()
    stored = json.loads((MODEL / 'crosstabs.json').read_text(encoding='utf-8'))
    check_vocabulary(stored, 'model/crosstabs.json')
    result = evaluate(stored['parcels'], stored.get('profiles'))
    result['building_rights']['parcels_without_elements'] = describe_unsurveyed(
        stored.get('parcels_without_elements', [])
    )
    save_text(MODEL / 'evaluation_responsibility.json', json.dumps(result, ensure_ascii=False, indent=1))
    report(result)


if __name__ == '__main__':
    main()
