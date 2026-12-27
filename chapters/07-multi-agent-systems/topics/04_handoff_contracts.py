"""
FUNDAMENTALS - Handoff contracts

When one agent gives work to another, treat it like an API between two teams. Write down both sides:

  TASK (what goes in)     goal, needed facts, limits, and the expected form of the answer
  REPORT (what comes out) a STATUS, the result, what is missing, and where the facts come from

The status is the important part. Agents like to sound successful, so give them an honest way to fail:
  DONE     complete result
  PARTIAL  some of it, plus a list of what is missing
  FAILED   nothing useful, plus the reason
Without PARTIAL, half an answer looks like a full one, and the lead builds on it.

Check a report when it arrives, like tool arguments in chapter 6. A broken report becomes FAILED. The lead then decides:
use it, ask again, use the partial result and say so, or call a person.

Read first:
  - Anthropic, multi-agent research system (objective, output format, boundaries): https://www.anthropic.com/engineering/multi-agent-research-system
  - Why do multi-agent LLM systems fail?: https://arxiv.org/abs/2503.13657

Run:  python topics/04_handoff_contracts.py
"""
from typing import Literal

from pydantic import BaseModel, ValidationError, model_validator

import _common  # noqa: F401


class Task(BaseModel):
    goal: str
    cities: list[str]
    answer_as: str = "one price in euros per city"
    max_tool_calls: int = 5


class Report(BaseModel):
    status: Literal["DONE", "PARTIAL", "FAILED"]
    prices: dict[str, float] = {}
    missing: list[str] = []
    source: str = ""

    @model_validator(mode="after")
    def honest(self) -> "Report":
        """The rules between the fields. A schema alone cannot express them."""
        if self.status == "DONE" and self.missing:
            raise ValueError("DONE, but something is missing")
        if self.status != "FAILED" and not self.source:
            raise ValueError("a result needs a source")
        return self


def receive(task: Task, raw: dict) -> Report:
    """The gate at the lead. The worker's own word is not enough: compare the report with the task."""
    try:
        report = Report(**raw)
    except ValidationError as e:
        return Report(status="FAILED", missing=[f"broken report: {e.errors()[0]['msg']}"])
    forgotten = [c for c in task.cities if c not in report.prices and c not in report.missing]
    if report.status != "FAILED" and forgotten:
        return report.model_copy(update={"status": "PARTIAL", "missing": report.missing + forgotten})
    return report


def lead_decides(report: Report) -> str:
    if report.status == "DONE":
        return f"answer: {report.prices}"
    if report.status == "PARTIAL":
        return f"answer: {report.prices}, and SAY that this is missing: {report.missing}"
    return f"ask a person: {report.missing}"


TASK = Task(goal="find hotel prices", cities=["Pune", "Delhi"])
RAW_REPORTS = {
    "good": {"status": "DONE", "prices": {"Pune": 60, "Delhi": 80}, "source": "hotel API"},
    "honest partial": {"status": "PARTIAL", "prices": {"Pune": 60}, "missing": ["Delhi"], "source": "hotel API"},
    "claims DONE, forgot Delhi": {"status": "DONE", "prices": {"Pune": 60}, "source": "hotel API"},
    "no source": {"status": "DONE", "prices": {"Pune": 60, "Delhi": 1}},
    "just text": {"answer": "Everything went great!"},
}

if __name__ == "__main__":
    for name, raw in RAW_REPORTS.items():
        report = receive(TASK, raw)
        print(f"{name:26} -> {report.status:7} -> {lead_decides(report)}")

# BREAK IT: in receive, delete the `if report.status != "FAILED" and forgotten` part with its return. The third report
# passes as DONE, and the user gets an answer without Delhi and without a warning.
