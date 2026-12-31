"""Versionable contracts for evidence verification jobs.

Implementations must be deterministic where possible, independently
reproducible, and explicit about unsupported or inconclusive checks.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Tuple


class VerificationStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    INCONCLUSIVE = "INCONCLUSIVE"
    UNSUPPORTED = "UNSUPPORTED"


@dataclass(frozen=True)
class Job:
    job_id: str
    asset_id: str
    claim_id: str
    check_type: str
    evidence_refs: Tuple[str, ...]
    ruleset_version: str
    nonce: str


@dataclass(frozen=True)
class Finding:
    check_type: str
    status: VerificationStatus
    explanation: str
    evidence_refs: Tuple[str, ...] = ()


@dataclass(frozen=True)
class WorkerResult:
    job_id: str
    worker_id: str
    ruleset_version: str
    findings: Tuple[Finding, ...]
    submitted_at: str
    signature: Optional[str] = None
    metadata: Mapping[str, str] = None
