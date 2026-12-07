"""Compare SmartPlate's greedy and branch-and-bound planners."""

import csv
import itertools
import json
import random
import statistics
import time
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

from branch_bound import branch_and_bound_planner
from planner import PRICES, apply_recipe, eligible_recipes, greedy_planner

BASE_DATE = date(2026, 12, 1)
MASTER_SEED = 3106
POOL_SIZES = (6, 12, 24, 40)
SCENARIOS_PER_SIZE = 15
DAYS = 5
SEARCH_LIMIT = 10000
OUTPUT_DIR = Path('results')


def make_scenario(recipes, pool_size, seed):
    # Create a test scenario using a fixed random seed
    rng = random.Random(seed)
    max_time = rng.choice((20, 25, 30, 40))
    dietary = rng.choice(([], [], [], ['vegetarian'], ['gluten_free']))
    eligible = eligible_recipes(recipes, max_time, dietary)
    # Make sure at least one recipe can be used
    if not eligible:
        dietary = []
        eligible = eligible_recipes(recipes, max_time, dietary)
    if not eligible:
        max_time = max(r['cooking_time'] for r in recipes)
        eligible = eligible_recipes(recipes, max_time, dietary)

    ingredients = sorted({ingredient for recipe in eligible
                          for ingredient in recipe['ingredients']})
    sample_size = min(len(ingredients), rng.randint(5, 11))
    selected = rng.sample(ingredients, sample_size)
    groceries = {}
    for ingredient in selected:
        expiry = BASE_DATE + timedelta(days=rng.choice((0, 1, 2, 3, 4, 7, 14)))
        groceries[ingredient] = [{
            'quantity': rng.randint(1, 4),
            'expiry': expiry.isoformat()
        }]
        # Sometimes add another batch with a later expiry date
        if rng.random() < 0.2:
            groceries[ingredient].append({
                'quantity': rng.randint(1, 2),
                'expiry': (expiry + timedelta(days=7)).isoformat()
            })
    return {'groceries': groceries, 'max_time': max_time,
            'dietary': dietary, 'start_date': BASE_DATE.isoformat(),
            'eligible_count': len(eligible)}


def plan_metrics(plan):
    # Calculate the main costs and totals for a meal plan
    meals = plan['meals']
    return {
        'grocery_cost': round(sum(m['grocery_cost'] for m in meals), 2),
        'cooking_minutes': sum(m['cooking_time'] for m in meals),
        'expired_unused_units': sum(m['wasted_units'] for m in meals),
        'repeated_dinners': sum(m['repeat_count'] for m in meals),
        'changed_meals': plan['changed_meals'],
    }


def run_planners(recipes, scenario, previous_plan=None,
                 max_states=SEARCH_LIMIT):
    # Run both planners with the same inputs and measure their runtime
    kwargs = {'days': DAYS, 'max_time': scenario['max_time'],
              'dietary': scenario['dietary'],
              'start_date': scenario['start_date'],
              'previous_plan': previous_plan}
    start = time.perf_counter()
    greedy = greedy_planner(recipes, deepcopy(scenario['groceries']), **kwargs)
    greedy_seconds = time.perf_counter() - start
    start = time.perf_counter()
    branch = branch_and_bound_planner(
        recipes, deepcopy(scenario['groceries']), max_states=max_states, **kwargs)
    branch_seconds = time.perf_counter() - start
    return greedy, greedy_seconds, branch, branch_seconds


def exhaustive_cost(recipes, scenario, days=3):
    # Check every possible meal combination for small test cases
    candidates = eligible_recipes(recipes, scenario['max_time'], scenario['dietary'])
    best = float('inf')
    for sequence in itertools.product(candidates, repeat=days):
        remaining = deepcopy(scenario['groceries'])
        previous = []
        cost = 0.0
        for day, recipe in enumerate(sequence):
            when = BASE_DATE + timedelta(days=day)
            remaining, details = apply_recipe(remaining, recipe, when, previous)
            cost += details['meal_cost']
            previous.append(recipe['name'])
        best = min(best, round(cost, 2))
    return best


def write_csv(path, rows):
    # Save the experiment results in a CSV file
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def svg_bar_chart(path, title, labels, groups, ylabel):
    # Create a simple bar chart and save it as an SVG file
    from html import escape
    import math
    width, height = 900, 460
    left, right, top, bottom = 92, 34, 75, 80
    pw, ph = width - left - right, height - top - bottom
    maximum = max((v for values in groups.values() for v in values), default=1)
    maximum = max(1, maximum * 1.16)
    colors = ('#3c7eab', '#d29444', '#4d9a82')
    text = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            f'<text x="{left}" y="38" font-family="Arial" font-size="22" font-weight="bold" fill="#1e293b">{escape(title)}</text>',
            f'<text x="20" y="{top+ph/2}" transform="rotate(-90 20 {top+ph/2})" font-family="Arial" font-size="13" fill="#334155">{escape(ylabel)}</text>']
    for i in range(5):
        val = maximum * i / 4
        y = top + ph * (1 - i / 4)
        text.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+pw}" y2="{y:.1f}" stroke="#e2e8f0"/>')
        text.append(f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="12" fill="#475569">{val:.1f}</text>')
    gap = pw / len(labels)
    names = list(groups)
    barwidth = min(50, gap * 0.70 / len(names))
    for index, label in enumerate(labels):
        cx = left + (index + 0.5) * gap
        text.append(f'<text x="{cx:.1f}" y="{top+ph+27}" text-anchor="middle" font-family="Arial" font-size="13" fill="#1e293b">{escape(str(label))}</text>')
        for j, name in enumerate(names):
            value = groups[name][index]
            x = cx - len(names) * barwidth/2 + j * barwidth
            barheight = max(0, ph * value/maximum)
            y = top+ph-barheight
            text.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{barwidth-3:.1f}" height="{barheight:.1f}" fill="{colors[j]}"/>')
    legend_y = height-23
    for j, name in enumerate(names):
        x = left + j * 215
        text.append(f'<rect x="{x}" y="{legend_y-11}" width="16" height="12" fill="{colors[j]}"/>')
        text.append(f'<text x="{x+23}" y="{legend_y}" font-family="Arial" font-size="12" fill="#334155">{escape(name)}</text>')
    text.append('</svg>')
    path.write_text('\n'.join(text), encoding='utf-8')


def summarize(rows):
    # Calculate average results for each recipe pool size
    summary = []
    for n in POOL_SIZES:
        subset = [row for row in rows if row['recipe_pool_size'] == n]
        total = len(subset)
        summary.append({
            'recipe_pool_size': n,
            'scenarios': total,
            'avg_greedy_cost': round(statistics.mean(r['greedy_total_cost'] for r in subset), 3),
            'avg_branch_cost': round(statistics.mean(r['branch_total_cost'] for r in subset), 3),
            'avg_cost_improvement_pct': round(100 * sum(r['greedy_total_cost'] - r['branch_total_cost'] for r in subset) / sum(r['greedy_total_cost'] for r in subset), 2),
            'avg_greedy_runtime_ms': round(1000 * statistics.mean(r['greedy_runtime_s'] for r in subset), 2),
            'avg_branch_runtime_ms': round(1000 * statistics.mean(r['branch_runtime_s'] for r in subset), 2),
            'avg_greedy_states': round(statistics.mean(r['greedy_states'] for r in subset), 1),
            'avg_branch_states': round(statistics.mean(r['branch_states'] for r in subset), 1),
            'optimality_proven_count': sum(r['optimality_proven'] for r in subset),
            'search_limit_count': sum(r['limit_reached'] for r in subset),
        })
    return summary


def create_report(rows, summary, replanning_rows, exhaustive_rows):
    # Write a short summary of the evaluation results
    count = len(rows)
    overall_greedy = sum(r['greedy_total_cost'] for r in rows)
    overall_branch = sum(r['branch_total_cost'] for r in rows)
    delta_pct = 100 * (overall_greedy - overall_branch) / overall_greedy
    proven = sum(r['optimality_proven'] for r in rows)
    limits = sum(r['limit_reached'] for r in rows)
    lines = [
        '# SmartPlate Stage 5 - Evaluation Results', '',
        '## Experiment setup', '',
        f'- **{count} simulated scenarios**: {SCENARIOS_PER_SIZE} each for recipe pools {list(POOL_SIZES)}.',
        f'- Base seed: **{MASTER_SEED}**; planning starts on **{BASE_DATE}**.',
        f'- Each scenario plans **{DAYS} dinners**, with randomized groceries, expiry dates, time limits, and dietary restrictions.',
        f'- Branch-and-bound checks at most **{SEARCH_LIMIT:,} child states** per scenario. Any capped result is **not proved optimal**.',
        '- Both methods use the same recipe pool, inventory transitions, and weighted objective.',
        '- Average runtimes are observed on the machine executing the experiment and vary by computer.',
        '- Costs are **weighted scores, not dollars**. Ingredient prices are illustrative.', '',
        '## Main comparison', '',
        '| Recipes | Scenarios | Avg greedy cost | Avg B&B cost | Relative score improvement | B&B proven optimal | B&B search capped |',
        '|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for row in summary:
        lines.append(f"| {row['recipe_pool_size']} | {row['scenarios']} | {row['avg_greedy_cost']:.2f} | {row['avg_branch_cost']:.2f} | {row['avg_cost_improvement_pct']:.1f}% | {row['optimality_proven_count']} | {row['search_limit_count']} |")
    lines += ['',
        f'Across all {count} scenarios, the total weighted score decreased from **{overall_greedy:.2f}** with greedy search to **{overall_branch:.2f}** with branch-and-bound (**{delta_pct:.1f}% lower**).',
        f'Optimality was proved in **{proven}/{count}** searches. The search limit was reached in **{limits}/{count}** searches.',
        '**Interpretation:** Branch-and-bound always starts with the greedy result, so its best returned cost is never higher. This does not mean every capped search found the global optimum.', '',
        '## Small-case exhaustive validation', '',
        '| Test | Recipes | Days | Exhaustive cost | Branch cost | Match |',
        '|---|---:|---:|---:|---:|---|',
    ]
    for row in exhaustive_rows:
        lines.append(f"| {row['case']} | {row['recipes']} | {row['days']} | {row['exhaustive_cost']:.2f} | {row['branch_cost']:.2f} | {'Yes' if row['matches'] else 'NO'} |")
    if replanning_rows:
        lines += ['', '## Replanning after grocery changes', '',
            f'- Tested **{len(replanning_rows)}** additional seeded grocery-change scenarios.',
            f"- Average dinners changed by branch-and-bound with a change penalty of 4: **{statistics.mean(r['branch_changed_meals'] for r in replanning_rows):.2f} of {DAYS}**.",
            f"- Average recalculated weighted score: **{statistics.mean(r['branch_replan_cost'] for r in replanning_rows):.2f}**.",
            '- A smaller number of changes does not necessarily mean a smaller total cost; the change penalty makes stability part of the objective.',
        ]
    lines += ['', '## What to discuss in the final report', '',
        '1. Compare the score, grocery spending, wasted units, total cooking time, runtime, and states explored using `scenario_results.csv`.',
        '2. Show the cost and runtime charts from the `results/` directory.',
        '3. Explain why the branch-and-bound heuristic finds complete plans before exploring all possibilities.',
        '4. Distinguish **proved optimum** from **best found at the search limit**.',
        '5. Explain limitations: synthetic data, per-unit purchase assumption, estimated prices, and completed dinners not being locked during replanning.',
        '6. Note that all results are generated from the included code and fixed seeds; rerun the program to reproduce them.',
    ]
    (OUTPUT_DIR / 'evaluation_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    # Run all test scenarios and save the results
    recipes = json.loads(Path('recipes.json').read_text(encoding='utf-8'))
    assert len(recipes) >= max(POOL_SIZES), 'Need at least 40 recipes.'
    OUTPUT_DIR.mkdir(exist_ok=True)
    rows = []
    replanning_rows = []

    for pool_size in POOL_SIZES:
        selected_recipes = recipes[:pool_size]
        for i in range(SCENARIOS_PER_SIZE):
            seed = MASTER_SEED + 1000 * pool_size + i
            scenario = make_scenario(selected_recipes, pool_size, seed)
            greedy, gt, branch, bt = run_planners(selected_recipes, scenario)
            if branch['total_cost'] > greedy['total_cost'] + 0.000001:
                raise AssertionError('Branch-and-bound returned a higher cost than greedy.')
            row = {
                'scenario_id': f'R{pool_size:02d}_{i+1:02d}',
                'seed': seed, 'recipe_pool_size': pool_size,
                'eligible_recipes': scenario['eligible_count'],
                'inventory_ingredients': len(scenario['groceries']),
                'max_cooking_time': scenario['max_time'],
                'dietary': ';'.join(scenario['dietary']) or 'none',
                'greedy_total_cost': greedy['total_cost'],
                'branch_total_cost': branch['total_cost'],
                'cost_improvement': round(greedy['total_cost'] - branch['total_cost'], 2),
                'greedy_runtime_s': round(gt, 6),
                'branch_runtime_s': round(bt, 6),
                'greedy_states': greedy['states_explored'],
                'branch_states': branch['states_explored'],
                'branch_pruned': branch['states_pruned'],
                'complete_plans_evaluated': branch['complete_plans'],
                'limit_reached': branch['limit_reached'],
                'optimality_proven': branch['optimality_proven'],
            }
            for prefix, plan in (('greedy', greedy), ('branch', branch)):
                for name, val in plan_metrics(plan).items():
                    row[prefix + '_' + name] = val
            rows.append(row)

            # Test replanning after removing an ingredient
            if pool_size == 12:
                previous_plan = [m['name'] for m in branch['meals']]
                changed = deepcopy(scenario)
                key = sorted(changed['groceries'])[i % len(changed['groceries'])]
                del changed['groceries'][key]
                gr, gr_t, br, br_t = run_planners(
                    selected_recipes, changed, previous_plan=previous_plan)
                replanning_rows.append({
                    'scenario_id': row['scenario_id'], 'removed_ingredient': key,
                    'greedy_replan_cost': gr['total_cost'],
                    'branch_replan_cost': br['total_cost'],
                    'greedy_changed_meals': gr['changed_meals'],
                    'branch_changed_meals': br['changed_meals'],
                    'branch_optimality_proven': br['optimality_proven'],
                    'branch_states': br['states_explored'],
                    'branch_runtime_s': round(br_t, 6),
                })

    # Compare branch-and-bound with exhaustive search on small recipe sets
    exhaustive_rows = []
    for case, n, days in [('tiny A', 3, 3), ('tiny B', 4, 3),
                          ('tiny C', 5, 3), ('tiny D', 4, 4)]:
        selected = recipes[:n]
        scenario = make_scenario(selected, n, MASTER_SEED + n + days)
        exhaustive = exhaustive_cost(selected, scenario, days)
        branch = branch_and_bound_planner(selected, scenario['groceries'], days=days,
            max_time=scenario['max_time'], dietary=scenario['dietary'],
            start_date=scenario['start_date'], max_states=None)
        passed = abs(exhaustive - branch['total_cost']) < 1e-6 and branch['optimality_proven']
        exhaustive_rows.append({'case': case, 'recipes': n, 'days': days,
            'exhaustive_cost': exhaustive, 'branch_cost': branch['total_cost'],
            'matches': passed})
        if not passed:
            raise AssertionError(f'Exhaustive validation failed for {case}')

    summary = summarize(rows)
    write_csv(OUTPUT_DIR / 'scenario_results.csv', rows)
    write_csv(OUTPUT_DIR / 'summary_by_pool.csv', summary)
    write_csv(OUTPUT_DIR / 'replanning_results.csv', replanning_rows)
    write_csv(OUTPUT_DIR / 'exhaustive_validation.csv', exhaustive_rows)
    labels = [str(s['recipe_pool_size']) for s in summary]
    svg_bar_chart(OUTPUT_DIR / 'cost_comparison.svg', 'Mean weighted plan cost by recipe pool',
                  labels, {'Greedy': [s['avg_greedy_cost'] for s in summary],
                           'Branch-and-bound': [s['avg_branch_cost'] for s in summary]},
                  'Weighted cost (lower is better)')
    svg_bar_chart(OUTPUT_DIR / 'runtime_comparison.svg', 'Mean runtime by recipe pool',
                  labels, {'Greedy': [s['avg_greedy_runtime_ms'] for s in summary],
                           'Branch-and-bound': [s['avg_branch_runtime_ms'] for s in summary]},
                  'Runtime (milliseconds)')
    svg_bar_chart(OUTPUT_DIR / 'states_comparison.svg', 'Mean states evaluated by recipe pool',
                  labels, {'Greedy': [s['avg_greedy_states'] for s in summary],
                           'Branch-and-bound': [s['avg_branch_states'] for s in summary]},
                  'States evaluated')
    create_report(rows, summary, replanning_rows, exhaustive_rows)
    print(f'Completed {len(rows)} seeded scenarios, {len(replanning_rows)} replanning tests, and {len(exhaustive_rows)} exhaustive checks.')
    print('\nPool | Greedy avg | B&B avg | B&B optimality proved | Search capped')
    for s in summary:
        print(f"{s['recipe_pool_size']:>4} | {s['avg_greedy_cost']:>10.2f} | {s['avg_branch_cost']:>7.2f} | {s['optimality_proven_count']:>20} | {s['search_limit_count']:>13}")
    print('\nOutputs saved in results/. Open results/evaluation_report.md for the full summary.')

main()