import json


class ReportGenerator:
    def as_text(self, result):
        lines = [f"Review report: {result.filename}",
                 f"Findings: {len(result.findings)}", "Metrics:"]
        for name, value in result.metrics.items():
            lines.append(f"  {name}: {value}")
        for item in result.findings:
            lines.append(
                f"[{item.rule_id}] {item.symbol} line {item.line}: "
                f"{item.observed} > {item.threshold}. {item.recommendation}"
            )
        return "\n".join(lines)

    def as_json(self, result):
        return json.dumps(result.to_dict(), indent=2)
 
