"""Summarize smoke episodes: outcome, parse failures, PredictVLM score informativeness.
usage: ~/miniconda3/envs/wmnav/bin/python logs/analyze_smoke.py ObjectNav_smoke ObjectNav_smoke_fixes ..."""
import pandas as pd, glob, re, ast, sys
for name in sys.argv[1:]:
    for base in sorted(glob.glob(f'logs/{name}/*/*')):
        try: df = pd.read_pickle(f'{base}/df_results.pkl')
        except FileNotFoundError: print(f'== {base}: no df_results.pkl'); continue
        last = df.iloc[-1]
        print(f'== {base}: steps {len(df)}, finish={last["finish_status"]}, dist={last["distance_to_goal"]:.2f} m, '
              f'stop_called={last["called_stopping"]}, parse_failures={int((df["success"]==0).sum())}')
        print('   actions:', list(df['action_number']))
        allzero = nonzero = missing = 0
        for d in glob.glob(f'{base}/step*/details.txt'):
            m = re.search(r'EVALUATOR_RESPONSE\n(.*?)\n\n', open(d).read(), re.S)
            try: ev = ast.literal_eval(m.group(1)).get('explorable_value', {})
            except Exception: missing += 1; continue
            vals = list(ev.values())
            if vals and all(v == 0 for v in vals): allzero += 1
            else: nonzero += 1
        print(f'   PredictVLM: all-zero={allzero} informative={nonzero} missing={missing}')
