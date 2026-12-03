import json
import pytest
from code_review_assistant import CodeAnalyzer, ReviewConfig
from code_review_assistant.cli import main


def test_cli_json_to_file(tmp_path):
    target = tmp_path / 'sample.py'
    target.write_text('def f(a,b,c,d,e,f): pass\n', encoding='utf-8')
    output = tmp_path / 'report.json'
    assert main([str(target), '--json', '--output', str(output)]) == 0
    report = json.loads(output.read_text())
    assert report['findings'][0]['rule_id'] == 'EXCESSIVE_PARAMETERS'


def test_cli_rejects_invalid_threshold(tmp_path):
    target = tmp_path / 'sample.py'
    target.write_text('pass\n')
    with pytest.raises(SystemExit) as exc:
        main([str(target), '--max-lines', '0'])
    assert exc.value.code == 2


def test_cli_prints_text(tmp_path, capsys):
    target = tmp_path / 'sample.py'
    target.write_text('pass\n')
    assert main([str(target)]) == 0
    assert 'Review report' in capsys.readouterr().out


def test_zero_detectors_does_not_fall_back_to_default():
    result = CodeAnalyzer(detectors=[]).analyze('def f(a,b,c,d,e,f): pass')
    assert result.findings == []
    assert result.metrics['detectors'] == 0


def test_reject_non_string_source():
    with pytest.raises(TypeError):
        CodeAnalyzer().analyze(None)


def test_nested_function_and_async():
    code = 'def outer():\n    async def inner(a,b,c,d,e,f): pass\n'
    result = CodeAnalyzer().analyze(code)
    assert any(f.symbol == 'inner' for f in result.findings)


def test_exact_parameter_threshold_is_not_flagged():
    assert CodeAnalyzer().analyze('def f(a,b,c,d,e): pass').findings == []


def test_non_utf8_input_returns_unicode_error(tmp_path):
    path = tmp_path / 'bad.py'
    path.write_bytes(b'\xff\xfe')
    with pytest.raises(UnicodeError):
        CodeAnalyzer().analyze_file(str(path))


@pytest.mark.parametrize(('source', 'status'), [('', 0), ('def broken(:', 2)])
def test_cli_empty_and_invalid_source(tmp_path, capsys, source, status):
    path = tmp_path / 'input.py'
    path.write_text(source, encoding='utf-8')
    if status == 0:
        assert main([str(path), '--json']) == 0
        assert json.loads(capsys.readouterr().out)['findings'] == []
    else:
        with pytest.raises(SystemExit) as exc:
            main([str(path)])
        assert exc.value.code == status
        assert 'Invalid Python syntax' in capsys.readouterr().err


def test_parameter_categories_and_named_method_receiver():
    source = """class Demo:
    @classmethod
    def build(cls, a, /, b, *items, c, **options):
        pass
"""
    result = CodeAnalyzer(config=ReviewConfig(max_parameters=4)).analyze(source)
    assert [(f.symbol, f.observed, f.threshold) for f in result.findings] == [
        ('build', 5, 4)
    ]
 
