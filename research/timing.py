"""Descriptive timing of the three V0 designs on Corpus B.

Controls: 3 warm-up runs, 15 measured repetitions, designs interleaved in random order
(fixed seed) for every repetition, same parsed-source string, time.perf_counter_ns.
Timings depend on this machine; they are not claims of general speed.
"""
import ast
import json
import platform
import random
import statistics
import tempfile
import time
from pathlib import Path

import numpy as np
from scipy.stats import linregress, wilcoxon

from research.change_tasks import DESIGNS, load, materialise
from research.corpus import corpus_b, label, read

REPS, WARM = 15, 3


def run():
    rng = random.Random(2026)
    files = corpus_b()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        fns = {d: load(d, materialise(d, None, tmp), detailed=True) for d in DESIGNS}
        for pkg, f in files:
            src = read(f)
            nodes = sum(1 for _ in ast.walk(ast.parse(src)))
            for _ in range(WARM):
                for d in DESIGNS:
                    fns[d](src)
            t = {d: [] for d in DESIGNS}
            parse = []
            for _ in range(REPS):
                order = list(DESIGNS) + ['parse']
                rng.shuffle(order)
                for d in order:
                    a = time.perf_counter_ns()
                    ast.parse(src) if d == 'parse' else fns[d](src)
                    (parse if d == 'parse' else t[d]).append((time.perf_counter_ns() - a) / 1e6)
            measurements = {**t, 'parse': parse}
            rows.append(dict(file=label(pkg, f), nodes=nodes,
                             **{d + '_ms': statistics.median(ms) for d, ms in measurements.items()},
                             within_module={d: dict(mean_ms=statistics.mean(ms),
                                                    sample_sd_ms=statistics.stdev(ms), raw_ms=ms)
                                            for d, ms in measurements.items()}))
    ok = [r for r in rows if r['nodes'] > 50]  # skip near-empty __init__ files for ratios
    res = dict(python=platform.python_version(), platform=platform.platform(), machine=platform.machine(),
               files=len(rows), files_used_for_ratios=len(ok), reps=REPS, warmup=WARM, interleaved=True)
    for d in ('function_registry', 'oo_modular'):
        ratio = np.array([r[d + '_ms'] / r['monolith_ms'] for r in ok])
        res[f'{d}_vs_monolith_ratio'] = dict(median=round(float(np.median(ratio)), 3), min=round(float(ratio.min()), 3),
                                              max=round(float(ratio.max()), 3),
                                              wilcoxon_p=float(wilcoxon([r[d + '_ms'] for r in ok], [r['monolith_ms'] for r in ok]).pvalue))
    res['median_parse_share_of_monolith_time'] = round(float(np.median([r['parse_ms'] / r['monolith_ms'] for r in ok])), 3)
    x = np.array([r['nodes'] for r in ok], float)
    for d in DESIGNS:
        y = np.array([r[d + '_ms'] for r in ok])
        lin = linregress(x, y)
        loglog = linregress(np.log(x), np.log(y))
        res[f'{d}_scaling'] = dict(ms_per_1000_nodes=round(lin.slope * 1000, 3), r_squared=round(lin.rvalue ** 2, 4),
                                   loglog_slope=round(loglog.slope, 3))
    for design in (*DESIGNS, 'parse'):
        totals = [sum(row['within_module'][design]['raw_ms'][i] for row in rows)
                  for i in range(REPS)]
        res.setdefault('corpus_summed_repetitions', {})[design] = dict(
            mean_ms=round(statistics.mean(totals), 3),
            sample_sd_ms=round(statistics.stdev(totals), 3),
            median_ms=round(statistics.median(totals), 3),
        )
    res['total_nodes_largest_file'] = int(x.max())
    out = Path(__file__).parent / 'results'
    (out / 'timing.json').write_text(json.dumps(dict(summary=res, files=rows), indent=2))
    return res


if __name__ == '__main__':
    print(json.dumps(run(), indent=1))
