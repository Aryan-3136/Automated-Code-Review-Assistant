"""Small transparent, reproducible functional benchmark (not field validation)."""
from __future__ import annotations
import json
import platform
from time import perf_counter_ns
from pathlib import Path
from code_review_assistant import CodeAnalyzer, ReviewConfig

CONFIG = ReviewConfig(max_function_lines=4, max_class_methods=2, max_parameters=3)
CASES = [
 ('clean', 'x = 2\n', []),
 ('params_over', 'def f(a,b,c,d): pass\n', ['EXCESSIVE_PARAMETERS']),
 ('params_boundary', 'def f(a,b,c): pass\n', []),
 ('method_over', 'def f():\n    a=1\n    b=2\n    c=3\n    d=4\n', ['LONG_METHOD']),
 ('method_boundary', 'def f():\n    a=1\n    b=2\n    c=3\n', []),
 ('class_over', 'class C:\n    def a(self): pass\n    def b(self): pass\n    def c(self): pass\n', ['LARGE_CLASS']),
 ('class_boundary', 'class C:\n    def a(self): pass\n    def b(self): pass\n', []),
 ('bound_method', 'class C:\n    def a(self,x,y,z): pass\n', []),
 ('async_params', 'async def f(a,b,c,d): pass\n', ['EXCESSIVE_PARAMETERS']),
 ('mixed', 'class C:\n    def a(self,x,y,z,w): pass\n    def b(self): pass\n    def c(self): pass\n', ['EXCESSIVE_PARAMETERS','LARGE_CLASS']),
 ('nested', 'def outer():\n    def inner(a,b,c,d): pass\n', ['EXCESSIVE_PARAMETERS']),
 ('single_kw', 'def f(a,*,b,c,d): pass\n', ['EXCESSIVE_PARAMETERS']),
]

def main():
    analyzer = CodeAnalyzer(config=CONFIG)
    records=[]
    tp=fp=fn=0
    for name, source, expected in CASES:
        actual=[f.rule_id for f in analyzer.analyze(source, filename=name).findings]
        a=set(actual); e=set(expected)
        tp+=len(a&e); fp+=len(a-e); fn+=len(e-a)
        records.append({'case':name,'expected':expected,'actual':actual,'match':sorted(actual)==sorted(expected)})
    p=tp/(tp+fp) if tp+fp else None
    r=tp/(tp+fn) if tp+fn else None
    rounds=1000
    source=CASES[9][1]
    start=perf_counter_ns()
    for _ in range(rounds):
        analyzer.analyze(source)
    elapsed_ms=(perf_counter_ns()-start)/1e6
    data={'description':'Hand-constructed rule-conformance checks; not independent real-world accuracy validation',
          'python':platform.python_version(),'case_count':len(CASES), 'exact_case_matches':sum(x['match'] for x in records),
          'tp':tp,'fp':fp,'fn':fn,'precision_on_constructed_cases':p,'recall_on_constructed_cases':r,
          'benchmark_repetitions':rounds,'total_time_ms':round(elapsed_ms,3),
          'mean_time_ms_per_analysis':round(elapsed_ms/rounds,5),'cases':records}
    output=Path('docs/research/experiment_results.json')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(data, indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in data.items() if k!='cases'},indent=2))
if __name__=='__main__': main()
