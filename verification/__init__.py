"""HAKUMADI distributed verification interfaces.

This package defines contracts only. It does not implement network transport,
mining, consensus, rewards, or ownership adjudication.
"""

from .contracts import Finding, Job, WorkerResult, VerificationStatus

__all__ = ["Finding", "Job", "WorkerResult", "VerificationStatus"]
