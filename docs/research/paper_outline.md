# Research paper outline — DRAFT (not a submitted manuscript)

**Working title:** Evaluating Modularity and Testability in an Object-Oriented Python Code Smell Detection Framework

**Research question:** Relative to a functionally equivalent monolithic baseline, how does an interchangeable-detector OO architecture affect source-code coupling indicators, extensibility effort, and testability for a small static analyzer?

**Hypothesis:** An interface-based modular design reduces the changes needed when adding a rule, but may increase the number of components and abstraction overhead.

## Planned sections

1. **Introduction** — Code smells and why extensibility and design quality matter.
2. **Related Work** — Review 10–15 authentic scholarly publications from roughly 2019–2026, prioritizing IEEE, ACM, Springer and Elsevier. Record DOI and verify each reference (not yet collected).
3. **Methodology** — Fixed dataset and rules, two architectures (monolithic baseline versus interchangeable detectors), identical thresholds, fair environment, and reproducible measurement scripts.
4. **System Architecture** — UML, SOLID/SRP/OCP rationale, Python AST parsing, detectors and report generation.
5. **Implementation and Test Design** — Core components, boundary cases, pytest tests.
6. **Results** — To be populated only after experiments. Report results for both architectures: tests/coverage, changed modules and modified lines for a new detector, imports/dependency counts, runtime (repeated trials), and detection precision/recall on an independently labeled sample.
7. **Discussion** — Tradeoffs, internal and external validity, threats (small code corpus, threshold sensitivity, subjective annotations).
8. **Conclusion and Future Work** — Findings supported by experiment; optional new rules and languages.
9. **References** — Consistent with the *faculty-approved* journal format.

## Experimental controls

- Use the **same Python files and thresholds** for both analyzer implementations.
- Compare output parity before architecture-level comparisons.
- Preserve runnable test commands, dataset licensing/provenance, raw metrics and environment versions.
- Do not equate code coverage with detection correctness.
- Use only verified academic references and genuine experiment measurements.

## Not yet completed

Baseline architecture implementation, curated evaluation corpus, literature review, journal-specific formatting, manuscript, Turnitin report, journal approval and submission. Nothing in this document implies those stages are complete.
