"""Build the offline English explorer from the published rows and verdicts."""

import json
from pathlib import Path
from frontier.chain_report import summarize
from frontier.lineage import tasks, miners, OWNERS, library


def render(root):
    records = [
        json.loads(s) for s in (root / "results/chains.jsonl").read_text().splitlines()
    ]
    audit = json.loads((root / "results/chain-audit.json").read_text())
    data = dict(
        report=summarize(records, audit),
        audit=audit,
        terms={r["model"] + "." + r["arm"]: r["terms"] for r in records},
        goals=[u.statement for u in tasks(records[0]["seed"])],
        examples=[u.training for u in miners()],
        history={u.name: u.statement + " := " + u.proof for u in library()},
        owners=OWNERS,
    )
    template = (root / "frontier/explorer.template").read_text()
    return template.replace(
        "__DATA__", json.dumps(data, sort_keys=True).replace("<", r"\u003c")
    )


if __name__ == "__main__":
    project = Path(__file__).resolve().parents[1]
    (project / "docs/chains.html").write_text(render(project))
