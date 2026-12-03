import argparse
from pathlib import Path

from .analyzer import CodeAnalyzer
from .models import ReviewConfig
from .reporting import ReportGenerator


def main(argv=None):
    parser = argparse.ArgumentParser(description="Review Python source code")
    parser.add_argument("file", help="Python file to check")
    parser.add_argument("--max-lines", type=int, default=30)
    parser.add_argument("--max-methods", type=int, default=10)
    parser.add_argument("--max-params", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output", help="Save the report to a file")
    args = parser.parse_args(argv)

    try:
        config = ReviewConfig(args.max_lines, args.max_methods, args.max_params)
        result = CodeAnalyzer(config=config).analyze_file(args.file)
        writer = ReportGenerator()
        report = writer.as_json(result) if args.json else writer.as_text(result)
        if args.output:
            Path(args.output).write_text(report + "\n", encoding="utf-8")
        else:
            print(report)
    except (ValueError, OSError, UnicodeError) as error:
        parser.exit(2, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
 
