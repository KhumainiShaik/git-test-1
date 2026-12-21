"""Run every technique of every member separately and record what it covered.

    python -m testing_support.run_coverage

Results go to coverage_results/. Each row is a fresh process. Statement and
branch figures come from coverage.py; condition figures come from
testing_support/conditions.py. A member's figures are measured over that
member's own modules.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from testing_support.team import LOGINS, NAMES

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
MEMBERS = {
    login: (name, modules) for login, name, modules in zip(LOGINS, NAMES, (
        ["smts/accounts.py", "smts/storage.py"], ["smts/market.py"],
        ["smts/orders.py"], ["smts/portfolio.py"]))
}
TECHNIQUES = {
    "equivalence_partition": "blackbox",
    "boundary_value": "blackbox",
    "category_partition": "blackbox",
    "decision_table": "blackbox",
    "random_based": "blackbox",
    "statement_coverage": "whitebox",
    "branch_coverage": "whitebox",
    "condition_coverage": "whitebox",
    "basis_path": "whitebox",
    "symbolic_execution": "whitebox",
    "concolic_testing": "whitebox",
}


def write(relative, text):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run(command, **environment):
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                          env={**os.environ, **environment})
    if done.returncode:
        raise SystemExit(f"failed: {' '.join(command)}\n{done.stdout}\n{done.stderr}")
    return done.stdout


def measure(folders, modules, scratch):
    """Return (tests passed, statement %, branch %, condition %, text report)."""
    data = f"--data-file={scratch / 'data'}"
    output = run([PYTHON, "-m", "coverage", "run", data, "--branch", "--source=smts",
                  "-m", "pytest", "-q", *folders])
    passed = int(re.search(r"(\d+) passed", output).group(1))
    include = [f"--include={','.join(modules)}"] if modules else []
    run([PYTHON, "-m", "coverage", "json", data, "-o", str(scratch / "c.json"), *include])
    totals = json.loads((scratch / "c.json").read_text())["totals"]
    report = run([PYTHON, "-m", "coverage", "report", "-m", data, *include])
    run([PYTHON, "-m", "pytest", "-q", *folders],
        SMTS_CONDITIONS=str(scratch / "cond.json"))
    seen = json.loads((scratch / "cond.json").read_text())
    wanted = {Path(m).stem for m in modules} if modules else None
    outcomes = [hit for key, pair in seen.items()
                if wanted is None or key.split(":")[0] in wanted for hit in pair]
    return (passed,
            100 * totals["covered_lines"] / totals["num_statements"],
            100 * totals["covered_branches"] / totals["num_branches"],
            100 * sum(outcomes) / len(outcomes),
            report)


def main():
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder)
        for member, (label, modules) in MEMBERS.items():
            for technique, kind in TECHNIQUES.items():
                *figures, report = measure(
                    [f"{member}/test/{kind}/{technique}"], modules, scratch)
                rows.append((label, technique, *figures))
                write(f"coverage_results/{member}/{technique}.txt",
                      f"{label} | {technique} | modules: {', '.join(modules)}\n"
                      f"{figures[0]} tests passed; condition outcomes {figures[3]:.1f}%\n\n"
                      f"{report}")
                print(f"{label} {technique:24} {figures[0]:5} "
                      f"{figures[1]:6.1f} {figures[2]:6.1f} {figures[3]:6.1f}")
        everything = [*MEMBERS, "integration_tests"]
        *combined, report = measure(everything, [], scratch)
        write("coverage_results/combined.txt", f"All tests | whole smts package\n\n{report}")

    header = ("| Member | Technique | Tests passed | Statement % | Branch % "
              "| Condition % |\n|---|---|---:|---:|---:|---:|\n")
    body = "".join(f"| {m} | {t} | {n} | {s:.1f} | {b:.1f} | {c:.1f} |\n"
                   for m, t, n, s, b, c in rows)
    averages = "| Member | Average statement % | Average branch % | Average condition % |\n"
    averages += "|---|---:|---:|---:|\n"
    for label, _ in MEMBERS.values():
        own = [r for r in rows if r[0] == label]
        averages += f"| {label} | " + " | ".join(
            f"{sum(r[i] for r in own) / len(own):.1f}" for i in (3, 4, 5)) + " |\n"
    short = [f"- {label}: {name} {value:.1f}%"
             for label, _ in MEMBERS.values()
             for name, i in (("statement", 3), ("branch", 4), ("condition", 5))
             for own in [[r for r in rows if r[0] == label]]
             for value in [sum(r[i] for r in own) / len(own)] if value < 90]

    def mark(value):
        return f"**{value:.1f}**" if value < 85 else f"{value:.1f}"

    weak = "".join(f"| {m} | {t} | {mark(s)} | {mark(b)} | {mark(c)} |\n"
                   for m, t, _, s, b, c in rows if min(s, b, c) < 85)
    targets = ("## Against the targets\n\n"
               "The plan asks for an average of at least 90% across a member's "
               "techniques. Averages still below it:\n\n"
               + ("\n".join(short) if short else "- none") + "\n\n"
               "An average can pass while single techniques do not. These runs are "
               "below 85% on at least one measure (bold):\n\n"
               "| Member | Technique | Statement % | Branch % | Condition % |\n"
               "|---|---|---:|---:|---:|\n" + weak)
    write("coverage_results/summary.md",
          "# Coverage by member and technique\n\n"
          "Every row is a separate run "
          "measured over that member's own modules ("
          + "; ".join(f"{name}: " + ", ".join(Path(m).stem for m in modules)
                      for name, modules in MEMBERS.values())
          + "). The shared "
          "`models.py` and the CLI appear only in the combined run.\n\n"
          f"Python {sys.version.split()[0]}.\n\n## Averages\n\n{averages}\n{targets}\n"
          f"## Each run\n\n{header}{body}\n## Combined\n\n"
          f"{combined[0]} tests passed. Statement {combined[1]:.1f}%, branch "
          f"{combined[2]:.1f}%, condition outcomes {combined[3]:.1f}% over the whole "
          "package including integration tests. Detail: [combined.txt](combined.txt).\n")
    write("coverage_results/summary.csv",
          "member,technique,tests_passed,statement_pct,branch_pct,condition_pct\n"
          + "".join(f"{m},{t},{n},{s:.2f},{b:.2f},{c:.2f}\n" for m, t, n, s, b, c in rows))


if __name__ == "__main__":
    main()
