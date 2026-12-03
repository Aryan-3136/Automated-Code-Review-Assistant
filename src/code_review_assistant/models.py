from dataclasses import dataclass, field, asdict


@dataclass(frozen=True)
class ReviewConfig:
    max_function_lines: int = 30
    max_class_methods: int = 10
    max_parameters: int = 5

    def __post_init__(self):
        limits = (self.max_function_lines, self.max_class_methods, self.max_parameters)
        if any(limit < 1 for limit in limits):
            raise ValueError("All limits must be positive")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    label: str
    symbol: str
    line: int
    observed: int
    threshold: int
    recommendation: str
    severity: str = "medium"


@dataclass
class AnalysisResult:
    filename: str
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, int] = field(default_factory=dict)

    def to_dict(self):
        return {
            "filename": self.filename,
            "metrics": self.metrics,
            "findings": [asdict(item) for item in self.findings],
        }
 
