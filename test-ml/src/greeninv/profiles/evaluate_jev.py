"""Hypothesis 3, test A with a model that reads images: TypeSafe's Jev is shown the aerial
image of every surveyed area with its outline drawn in and asked for its care profile.

    TYPESAFE_API_KEY=… python -m greeninv.profiles.evaluate_jev            # every surveyed area
    TYPESAFE_API_KEY=… python -m greeninv.profiles.evaluate_jev --areas 40 # the first 40 of a fixed random order

The model learns nothing from the survey: every area is a test.  It gets what the forest
of test A gets — the image, the size and width of the area, its height above ground, the
public ground group — and every profile with the description of the BBL standard.

Answers are kept under cache/jev and never asked for twice.  The key is read from the
environment and written nowhere.  Nothing but the image, those numbers and the list of
profiles is sent.  Writes model/evaluation_profiles_jev.json.

An answer is kept under the number of its area in the survey, so the folder holds for one
survey only: cache/jev/survey.txt names it (profile_features.survey_stamp), and with
another survey the script stops instead of setting paid answers beside other areas.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from PIL import Image, ImageDraw

from greeninv.core.config import CACHE, MODEL, ROOT, save_text, utf8_output
from greeninv.core.table import CATEGORIES, GROUND_GROUPS
from greeninv.data.geoadmin import ServiceError, parts_of
from greeninv.data.imagery import IMAGE_CELL, aerial
from greeninv.data.survey import load_survey
from greeninv.profiles import evaluate as ep
from greeninv.profiles import features as pf

API = 'https://api.typesafe.ai/v1/systemone'
MODEL_NAME = 'jev-latest'
PRICE = 0.042e-6  # $ per input token (docs.typesafe.ai/models, 30 November 2026)
BUDGET = 3.0  # $: the run stops asking before it spends more
SIDE = 768  # pixels of the image sent
NARROWEST, WIDEST = 16.0, 300.0  # m shown: at least and at most
AROUND = 1.5  # the image is this many times as wide as the area
THREADS = 6
SEED = 1
TAXONOMY = ROOT / 'docs' / 'BBL-TARGET-TAXONOMY.md'
QUESTION = (
    'Which care profile of the Swiss federal standard for green-space maintenance does the area outlined in magenta '
    'belong to? Judge by what the outlined area itself looks like in the aerial image, by its size and by its height '
    'above ground.'
)
# What a profile is, where the standard has no chapter on it: a plain reading of its name.
GLOSS = {
    'Gebrauchsrasen grossflächig': 'ordinary lawn as Gebrauchsrasen kleinflächig, on a large contiguous area',
    'Wechselflor': 'bed of seasonal flowers that are replanted during the year',
    'Parkwald': 'park-like woodland: trees with little undergrowth, inside a park or garden',
    'Wald': 'forest: a closed stand of trees',
    'Dach, intensiv begrünt': 'roof with an intensive planting, a roof garden',
    'Flachdach ohne Bewuchs': 'flat roof without vegetation',
    'Steildach': 'pitched roof',
    'Dachterrasse': 'roof terrace',
    'Asphaltbelag': 'asphalt surface',
    'Holzhäckselbelag': 'surface of wood chips',
    'Fallschutzplatten / -beläge': 'rubber safety surfacing under play equipment',
    'Naturstein-Pflästerung': 'paving of natural stone setts',
    'Anderes': 'anything that fits no other profile',
}


def descriptions(profiles: list) -> dict:
    """For every care profile in use what the BBL standard says it is, from the table of
    docs/BBL-TARGET-TAXONOMY.md; where the standard is silent, GLOSS."""
    said = {}
    for line in TAXONOMY.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 8 and cells[0].isdigit() and cells[6] not in ('–', '-', ''):
            said[cells[1]] = cells[6]
    return {name: said.get(name) or GLOSS.get(name) or name for name, _ in profiles}


def picture(geom) -> tuple[str, float]:
    """The aerial image around an area, SIDE pixels square, the outline in magenta: as
    base64 JPEG, and the width it shows in metres."""
    minx, miny, maxx, maxy = geom.bounds
    width = min(WIDEST, max(NARROWEST, AROUND * max(maxx - minx, maxy - miny)))
    width = round(width / IMAGE_CELL) * IMAGE_CELL
    x0 = round(((minx + maxx - width) / 2) / IMAGE_CELL) * IMAGE_CELL
    y0 = round(((miny + maxy - width) / 2) / IMAGE_CELL) * IMAGE_CELL
    img = Image.fromarray(aerial((x0, y0, x0 + width, y0 + width))).resize((SIDE, SIDE), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    px = lambda c: ((c[0] - x0) / width * SIDE, (y0 + width - c[1]) / width * SIDE)
    for poly in parts_of(geom):
        for ring in [poly.exterior, *poly.interiors]:
            pts = [px(c) for c in ring.coords]
            d.line(pts, fill=(0, 0, 0), width=5)
            d.line(pts, fill=(255, 0, 255), width=3)
    buffer = io.BytesIO()
    img.save(buffer, 'JPEG', quality=90)
    return base64.b64encode(buffer.getvalue()).decode(), width


class Refused(RuntimeError):
    """The service refused a request for a reason that will not go away by asking again."""


def usable(answer, options: dict) -> bool:
    """Whether an answer names one of the profiles it was offered."""
    try:
        return answer['answers']['profile']['choice'] in options
    except (KeyError, TypeError):
        return False


def ask(i: int, geom, facts: dict, options: dict, key: str) -> dict | None:
    """The model's answer for surveyed area number `i` — from cache/jev where it is there.
    None where the service gives none.  Raises Refused."""
    f = CACHE / 'jev' / f'{i}.json'
    if f.exists():
        try:
            kept = json.loads(f.read_text(encoding='utf-8'))
            if usable(kept, options):
                return kept
        except ValueError:
            pass
        if not key:
            return None  # a damaged file and no key to ask again: an area without an answer
    try:
        image, width = picture(geom)
    except ServiceError:
        return None
    body = {
        'model': MODEL_NAME,
        'state': {
            'aerial_image': 'area-image',
            'about_the_image': f'Aerial photograph taken from straight above, Switzerland, north at the top, {width:.0f} m wide. '
            'The area in question is outlined in magenta.',
            **facts,
        },
        'assets': {'area-image': {'type': 'image', 'format': 'jpg', 'data_base64': image}},
        'questions': {'profile': {'type': 'choice', 'instructions': QUESTION, 'criteria': options}},
    }
    headers = {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json',
        'TypeSafe-Danger-Zone-Images': 'true',
    }
    for attempt in range(5):
        try:
            r = requests.post(API, headers=headers, json=body, timeout=(10, 120))
        except requests.RequestException:
            time.sleep(2**attempt)
            continue
        if r.status_code == 200:
            try:
                answer = r.json()
            except ValueError:
                answer = None
            if usable(answer, options):  # only an answer is kept: anything else would be read back for good
                save_text(f, json.dumps(answer))
                return answer
        elif r.status_code not in (429, 529) and r.status_code < 500:
            raise Refused(f'the service refused the request: HTTP {r.status_code} {r.text[:300]}')
        time.sleep(2**attempt)
    return None


def _progress(n: int, of: int, spent: int) -> None:
    if n % 100 == 0:
        print(f'  {n} of {of} areas; {spent / 1e6:.2f} million tokens, $ {spent * PRICE:.3f}', flush=True)


def main() -> None:
    utf8_output()
    ap = argparse.ArgumentParser(description='Test A of hypothesis 3 with TypeSafe Jev.')
    ap.add_argument('--areas', type=int, help='only the first so many areas of a fixed random order')
    args = ap.parse_args()
    key = os.environ.get('TYPESAFE_API_KEY')
    survey = load_survey()
    polys, profiles = survey['polys'], survey['profiles']
    truth = np.array([q['profile'] for q in polys])
    size = np.array([q['geom'].area for q in polys])
    site = np.array([q['site'] if q['site'] is not None else -1 for q in polys])
    parcel = np.array([q['parcel'] if q['parcel'] is not None else -1 for q in polys])
    made_for = CACHE / 'jev' / 'survey.txt'
    if not made_for.exists():
        save_text(made_for, pf.survey_stamp(survey) + '\n')
    elif made_for.read_text(encoding='utf-8').strip() != pf.survey_stamp(survey):
        sys.exit(
            'cache/jev holds answers for another version of the survey: they are kept by the number of an area, '
            'which now means another area. Move the folder away to ask again.'
        )
    in_use = sorted(set(truth.tolist()))
    options = {
        name: text
        for (name, _), text in zip(profiles, descriptions(profiles).values())
        if profiles.index((name, _)) in in_use
    }
    number = {name: i for i, (name, _) in enumerate(profiles)}

    # What the forest of test A is given beside the image, as plain facts per area.
    rows, names = ep.area_features(pf.load(survey), survey)
    rows = np.nan_to_num(rows, nan=-1.0)
    col = names.index
    main_group = ep.main_group_of(rows, names)

    def facts(i: int) -> dict:
        g = polys[i]['geom']
        known = main_group[i] >= 0
        return {
            'size_of_the_area_m2': round(g.area, 1),
            'mean_width_of_the_area_m': round(2 * g.area / max(g.length, 0.01), 1),
            'height_above_ground_m': {'mean': round(float(rows[i, col('height_mean')]), 1),
                                      'highest': round(float(rows[i, col('height_highest_mean')]), 1)} if known else 'unknown',
            'ground_in_the_public_habitat_map': GROUND_GROUPS[main_group[i]].replace('_', ' ') if known else 'unknown',
        }  # fmt: skip

    order = np.random.default_rng(SEED).permutation(len(polys))[: args.areas or len(polys)]
    cached = sum((CACHE / 'jev' / f'{i}.json').exists() for i in order)
    if cached < len(order) and not key:
        sys.exit('set TYPESAFE_API_KEY to ask for the areas that are not in cache/jev yet')
    answers, spent, written = {}, 0, 0
    with ThreadPoolExecutor(THREADS) as pool:
        try:
            asked = zip(order, pool.map(lambda i: ask(int(i), polys[i]['geom'], facts(int(i)), options, key), order))
            for n, (i, answer) in enumerate(asked, 1):
                if answer:
                    answers[int(i)] = answer
                    spent += answer.get('usage', {}).get('input_tokens', 0)
                    written += answer.get('usage', {}).get('output_tokens', 0)
                _progress(n, len(order), spent)
                if spent * PRICE > BUDGET:
                    sys.exit(f'stopped at the budget of $ {BUDGET}')
        except Refused as err:
            sys.exit(str(err))

    if not answers:
        sys.exit('no area has an answer')

    done = np.array(sorted(answers))
    said = np.array([number[answers[i]['answers']['profile']['choice']] for i in done])
    confidence = np.array([answers[i]['answers']['profile'].get('confidence') or 0.0 for i in done])
    category = np.array([CATEGORIES.index(c) for _, c in profiles])
    merged_names = sorted({ep.without_variant(name) for name, _ in profiles})
    merged = np.array([merged_names.index(ep.without_variant(name)) for name, _ in profiles])
    t, w = truth[done], size[done]
    fold = ep.folds_of(ep.units_of(site, parcel))  # as in profiles/evaluate.py
    table = ep.table_per_area(truth, size, main_group, fold, len(profiles))[done]
    # the forest of test A on the same areas, once per seed (profiles/evaluate.py keeps what it said)
    stored = CACHE / 'profile_predictions.npz'
    forest = None
    if stored.exists():
        with np.load(stored) as kept:
            if 'stamp' in kept and str(kept['stamp']) == pf.stamp(survey) and 'per_area_seeds' in kept:
                forest = kept['per_area_seeds'][:, done]
    sure = confidence >= 0.5

    def scores(guess: np.ndarray | None) -> dict | None:
        """The shares of the area that are right; for several runs (one row each) their mean."""
        if guess is None:
            return None
        runs = np.atleast_2d(guess)
        mean = lambda level=None, weight=w: round(float(np.mean([ep.right(t, g, weight, level) for g in runs])), 4)
        return {'profile': mean(), 'without_variants': mean(merged), 'category': mean(category),
                'profile_by_number_of_areas': mean(weight=np.ones(len(t)))}  # fmt: skip

    result = {
        'hypothesis': 3, 'test': 'A, outline given', 'model': next(iter(answers.values()))['model'] if answers else MODEL_NAME,
        'limit': ep.LIMIT, 'areas_asked': len(order), 'areas_answered': len(done), 'surveyed_m2': round(float(w.sum())),
        'input_tokens': spent, 'output_tokens': written, 'tokens_per_area': round(spent / max(1, len(done))),
        'cost_usd': round(spent * PRICE, 4), 'cost_is': 'the input tokens at the list price; the answers written are not in it',
        'jev': scores(said), 'forest_on_the_same_areas': scores(forest), 'table_on_the_same_areas': scores(table),
        'where_jev_is_sure': {'confidence_from': 0.5, 'areas': int(sure.sum()), 'share_of_the_area': round(float(w[sure].sum() / w.sum()), 3),
                              'right': ep.right(t[sure], said[sure], w[sure]) if sure.any() else None},
        'profiles': ep.per_profile(t, said, w, profiles),
    }  # fmt: skip
    result['holds'] = bool(
        result['jev']['profile'] >= ep.LIMIT and result['jev']['profile'] > result['table_on_the_same_areas']['profile']
    )
    name = 'evaluation_profiles_jev.json' if not args.areas else f'evaluation_profiles_jev_{args.areas}.json'
    save_text((CACHE if args.areas else MODEL) / name, json.dumps(result, ensure_ascii=False, indent=1))

    pc = lambda v: '  –' if v is None else f'{100 * v:.0f} %'
    print(f'{len(done)} of {len(order)} areas answered by {result["model"]}; {result["surveyed_m2"] / 1e4:.1f} ha; '
          f'{spent / 1e6:.2f} million tokens ({result["tokens_per_area"]} an area), $ {result["cost_usd"]}')  # fmt: skip
    print(f'{"share of the area right":28s}{"profile":>9s}{"no variants":>13s}{"category":>10s}{"by number":>11s}')
    for label, s in (
        ('Jev', result['jev']),
        ('forest (test A)', result['forest_on_the_same_areas']),
        ('table', result['table_on_the_same_areas']),
    ):
        if s:
            print(
                f'{label:28s}{pc(s["profile"]):>9s}{pc(s["without_variants"]):>13s}{pc(s["category"]):>10s}{pc(s["profile_by_number_of_areas"]):>11s}'
            )
    s = result['where_jev_is_sure']
    print(
        f'where Jev is sure (confidence from 0.5): {s["areas"]} areas, {pc(s["share_of_the_area"])} of the area, {pc(s["right"])} right'
    )
    print(f'Holds: {"yes" if result["holds"] else "no"}')
    print(f'\n{"profile":44s}{"surveyed":>10s} {"found":>7s} {"pure":>6s}')
    for pname, v in sorted(result['profiles'].items(), key=lambda kv: -kv[1]['surveyed_m2'])[:22]:
        print(f'{pname[:44]:44s}{v["surveyed_m2"] / 1e4:8.2f} ha {pc(v["found"]):>7s} {pc(v["pure"]):>6s}')


if __name__ == '__main__':
    main()
