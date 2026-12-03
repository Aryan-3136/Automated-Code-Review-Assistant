import pytest
from code_review_assistant import CodeAnalyzer, ReviewConfig
from code_review_assistant.detectors import SmellDetector
from code_review_assistant.models import Finding
from code_review_assistant.reporting import ReportGenerator


def test_detect_excessive_parameters():
    result = CodeAnalyzer().analyze('def add(a,b,c,d,e,f): return 1')
    assert [(f.rule_id, f.observed) for f in result.findings] == [('EXCESSIVE_PARAMETERS', 6)]


def test_excludes_self_from_method_parameter_count():
    result = CodeAnalyzer(config=ReviewConfig(max_parameters=2)).analyze(
        'class A:\n    def run(self, a, b): return a + b\n')
    assert not result.findings


def test_detect_long_method():
    source = 'def f():\n' + ''.join('    x = 1\n' for _ in range(5))
    result = CodeAnalyzer(config=ReviewConfig(max_function_lines=3)).analyze(source)
    assert any(f.rule_id == 'LONG_METHOD' and f.observed == 6 for f in result.findings)


def test_detect_large_class():
    source = 'class Service:\n' + ''.join(f'    def m{i}(self): pass\n' for i in range(4))
    result = CodeAnalyzer(config=ReviewConfig(max_class_methods=3)).analyze(source)
    assert any(f.rule_id == 'LARGE_CLASS' and f.observed == 4 for f in result.findings)


def test_invalid_syntax_is_safe():
    with pytest.raises(ValueError, match='Invalid Python syntax'):
        CodeAnalyzer().analyze('def fail(:')


def test_reject_non_python_extension(tmp_path):
    path = tmp_path / 'example.txt'
    path.write_text('print(1)')
    with pytest.raises(ValueError, match='Only .py'):
        CodeAnalyzer().analyze_file(str(path))


def test_metrics_and_no_findings():
    result = CodeAnalyzer().analyze('x = 3\n')
    assert result.metrics['source_lines'] == 1
    assert result.metrics['classes'] == 0
    assert result.findings == []


def test_report_contains_evidence():
    result = CodeAnalyzer().analyze('def g(a,b,c,d,e,f): pass')
    text = ReportGenerator().as_text(result)
    assert 'EXCESSIVE_PARAMETERS' in text
    assert 'Review report' in text
    assert 'EXCESSIVE_PARAMETERS' in ReportGenerator().as_json(result)


def test_config_validation():
    with pytest.raises(ValueError, match='positive'):
        ReviewConfig(max_function_lines=0)


def test_detector_contract_and_polymorphism():
    class CustomDetector(SmellDetector):
        def detect(self, tree, config):
            return [Finding('CUSTOM', 'Custom', 'module', 1, 2, 1, 'Review manually')]
    result = CodeAnalyzer(detectors=[CustomDetector()]).analyze('pass')
    assert [f.rule_id for f in result.findings] == ['CUSTOM']


def test_invalid_detector_rejected():
    with pytest.raises(TypeError, match='SmellDetector'):
        CodeAnalyzer(detectors=[object()])


def test_async_function_and_keyword_parameters():
    result = CodeAnalyzer(config=ReviewConfig(max_parameters=2)).analyze(
        'async def fetch(a, *, b, c):\n    return a\n')
    assert result.findings[0].observed == 3
 
