"""Generate the full corpus manifest with source fingerprints and baseline counts."""
import csv
from collections import Counter
from pathlib import Path

from code_review_assistant import CodeAnalyzer
from research.corpus import corpus_a, corpus_b, label, read, sha256, versions

OUT = Path(__file__).parent / 'results'


def run():
    analyzer = CodeAnalyzer()
    subset = {path for _, path in corpus_a()}
    release = versions()
    rows = []
    for package, path in corpus_b():
        name = label(package, path)
        result = analyzer.analyze(read(path), name)
        counts = Counter(finding.rule_id for finding in result.findings)
        rows.append({
            'file': name, 'package': package, 'version': release[package],
            'sha256': sha256(path), 'in_corpus_a': path in subset,
            'source_lines': result.metrics['source_lines'],
            'functions': result.metrics['functions'], 'classes': result.metrics['classes'],
            'long_method': counts['LONG_METHOD'], 'large_class': counts['LARGE_CLASS'],
            'excessive_parameters': counts['EXCESSIVE_PARAMETERS'],
            'warnings': len(result.findings),
        })
    OUT.mkdir(exist_ok=True)
    with (OUT / 'dataset_manifest.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == '__main__':
    print(f'{len(run())} files recorded')
