import json
import math

from dataclasses import dataclass
from pathlib import Path


class BaselineError(ValueError):
    pass

@dataclass(frozen=True)
class BenchmarkSnapshot:
    directory: Path
    document: dict
    environment: dict

    @property
    def config(self) -> dict
        return self.document["config"]
    
    @property
    def summary(self) -> dict:
        return self.document["summary"]
    
    @property
    def launch_type(self) -> str:
        return self.summary["launch_type"]
    
def read_json(path: Path) -> dict:
    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as exc:
        raise BaselineError(
            f"Cannot read artifact: {path}"
        ) from exc
    
    if not isinstance(data ,dict):
        raise BaselineError(
            f"Expected JSON object: {path}"
        )
    
    return data

def validate_snapshot(
    snapshot: BenchmarkSnapshot,
) -> None:
    document = snapshot.document

    if document.get("schema_version") != 1:
        raise baselineError(
            "Unsupported summary schema"
        )
    
    if document.get("timing_unit") != "ms":
        raise BaselineError(
            "Expected millisecond timing"
        )
    
    try:
        config = snapshot.config
        summary = snapshot.summary

        if snapshot.launch_type not in {"cold", "warm", "hot"}:
            raise BaselineError(
                "Unknown launch type"
            )
        
        if config["launch_type"] != snapshot.launch_type:
            raise BaselineError(
                "Inconsistent launch type"
            )
        
        requested = summary["requested_runs"]

        counts = [
            summary["successful_runs"],
            summary["failed_runs"],
            summary["invalid_runs"],
        ]

        if (type(requested) is not int or requested <= 0 or any(type(n) is not int or n < 0 for n in counts) or sum(counts) != requested or config ["iterations"] != requested):
            raise BaselineError(
                "Inconsistent run counts"
            )
        
        rate = summary["success_rate"]

        if not math.isclose(rate, counts[0] / requested, abs_tol=1e-9, ):
            raise BaselineError(
                "Inconsistent success rate"
            )
    
    except (KeyError, TypeError) as exc:
        raise BaselineError(
            "Invalid benchmark summary structure"
        ) from exc


def load_snapshot(
    directory: Path,
) -> BenchmarkSnapshot:

    snapshot = BenchmarkSnapshot(
        directory=directory,
        document=read_json(
            directory / "summary.json"
        ),
        environment=read_json(
            directory / "environment.json"
        ),
    )

    validate_snapshot(snapshot)

    return snapshot

def nested_value(
    data: dict,
    path: str,
):

    value = data

    for key in path.split("."):
        if not isinstance(value, dict):
            return None
        
        value = value.get(key)
    
    return value

DEFAULT_ENVIRONMENT_FIELDS = (
    "host.os",
    "host.release",
    "host.architecture",
    "android.api_level",
    "android.product",
    "android.abi",
    "android.build_fingerprint",
)

def compare_compatibility(
    baseline: BenchmarkSnapshot,
    candidate: BenchmarkSnapshot,
    *,
    environment_fields: tuple[str, ...] = (
        DEFAULT_ENVIRONMENT_FIELDS
    ),
) -> list[str]:

    issues: list[str] = []

    def compare(
        name: str,
        old,
        new,
    ) -> None:

        if old is None or new is None:
            issues.append(
                f"{name}: missing metadata"
            )
        
        elif old != new:
            issues.append(
                f"{name}:{old!r} != {new!r}"
            )
    
    
    compare(
        "launch_type",
        baseline.launch_type,
        candidate.launch_type
    )

    for field in (
        "schema_version",
        "timing_unit",
        "percentile_method",
        "stddev_method",
    ):
        compare(
            field,
            baseline.document.get(field),
            candidate.document.get(field),
        )

    for field in (
        "iterations",
        "warmup_runs",
        "interval_seconds",
    ):

        compare(
            f"config.{field}",
            baseline.config.get(field),
            candidate.config.get(field),
        )
    
    for field in environment_fields:
        compare(
            field,
            nested_value(
                baseline.environment, field
            ),
            nested_value(
                candidate.environment, field
            ),
        )
    
    return issues