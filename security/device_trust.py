"""Provider-neutral device trust contracts.

This module deliberately does not claim that a client-supplied device report is
hardware-attested. Platform evidence must be verified by a trusted backend
provider using maintained trust roots and documented validation procedures.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Protocol


class TrustStatus(str, Enum):
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    UNVERIFIED = "UNVERIFIED"
    UNSUPPORTED = "UNSUPPORTED"
    INCONCLUSIVE = "INCONCLUSIVE"


@dataclass(frozen=True)
class DeviceTrustRequest:
    challenge_id: str
    nonce: str
    platform: str
    app_id: str
    issued_at: str
    expires_at: str


@dataclass(frozen=True)
class DeviceTrustResult:
    status: TrustStatus
    provider: str
    device_key_id: Optional[str]
    verified_claims: Mapping[str, str]
    reason_codes: tuple[str, ...]
    checked_at: str


class DeviceTrustProvider(Protocol):
    """Backend verifier for a platform-specific attestation response."""

    def verify(
        self,
        request: DeviceTrustRequest,
        attestation_response: bytes,
    ) -> DeviceTrustResult:
        """Verify response binding, authenticity, freshness, and policy.

        Implementations must fail closed. They must not accept client-parsed
        verdict JSON as proof of provider authenticity.
        """
        ...
