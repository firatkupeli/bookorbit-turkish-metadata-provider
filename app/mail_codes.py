"""Per-file email challenges. Codes are never stored in plaintext or put in URLs."""

import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass

from app.errors import ProviderError

CODE_TTL = 600
MAX_ATTEMPTS = 5
MAX_CHALLENGES = 64


@dataclass
class MailChallenge:
    identifier: str
    request_id: str
    email: str
    recipient: str
    file_digest: str
    otp_digest: bytes
    expires: float
    state: str = "dispatching"
    attempts: int = 0


class MailCodes:
    def __init__(self):
        self.secret = secrets.token_bytes(32)
        self.jobs: dict[str, MailChallenge] = {}

    def digest(self, identifier, code):
        return hmac.digest(self.secret, (identifier + ":" + code).encode(), "sha256")

    def cleanup(self):
        now = time.monotonic()
        self.jobs = {key: job for key, job in self.jobs.items() if job.expires > now}

    def close(self):
        self.jobs.clear()
        self.secret = secrets.token_bytes(32)

    def duplicate(self, request_id, email, recipient, file_digest):
        self.cleanup()
        previous = next((j for j in self.jobs.values() if j.request_id == request_id), None)
        if previous and (previous.email, previous.recipient, previous.file_digest) != (
            email,
            recipient,
            file_digest,
        ):
            raise ProviderError("mail_code_binding_changed", 409)
        return previous

    def issue(self, request_id, email, recipient, content):
        self.cleanup()
        if len(self.jobs) >= MAX_CHALLENGES:
            raise ProviderError("mail_code_capacity", 429, 60)
        file_digest = hashlib.sha256(content).hexdigest()
        for old in self.jobs.values():
            if (old.email, old.recipient, old.file_digest) == (email, recipient, file_digest):
                if old.state in ("issued", "delivery_unknown"):
                    old.state, old.otp_digest = "superseded", b""
        identifier = secrets.token_urlsafe(32)
        code = f"{secrets.randbelow(1000000):06d}"
        job = MailChallenge(
            identifier,
            request_id,
            email,
            recipient,
            file_digest,
            self.digest(identifier, code),
            time.monotonic() + CODE_TTL,
        )
        self.jobs[identifier] = job
        return job, code

    def get(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", identifier):
            raise ProviderError("mail_code_expired", 410)
        self.cleanup()
        job = self.jobs.get(identifier)
        if job is None:
            raise ProviderError("mail_code_expired", 410)
        return job

    def verify(self, identifier, code, email, recipient, content):
        job = self.get(identifier)
        if job.state in ("sending", "accepted", "unknown"):
            raise ProviderError("mail_code_used", 409)
        if job.state == "blocked" or job.attempts >= MAX_ATTEMPTS:
            raise ProviderError("mail_code_attempts", 403)
        if job.state not in ("issued", "delivery_unknown"):
            raise ProviderError("mail_code_unavailable", 409)
        if (job.email, job.recipient) != (email, recipient):
            raise ProviderError("mail_code_binding_changed", 409)
        if not hmac.compare_digest(job.file_digest, hashlib.sha256(content).hexdigest()):
            raise ProviderError("mail_code_file_changed", 409)
        job.attempts += 1
        valid = isinstance(code, str) and re.fullmatch(r"[0-9]{6}", code)
        if not valid or not hmac.compare_digest(job.otp_digest, self.digest(identifier, code)):
            if job.attempts >= MAX_ATTEMPTS:
                job.state, job.otp_digest = "blocked", b""
                raise ProviderError("mail_code_attempts", 403)
            raise ProviderError("mail_code_invalid", 403)
        return job

    def consume(self, job):
        job.state, job.otp_digest = "sending", b""


def challenge_response(job, preview=False):
    return {
        "challenge_id": job.identifier,
        "expires_in": max(0, int(job.expires - time.monotonic())),
        "resend_after": max(0, int(60 - (CODE_TTL - (job.expires - time.monotonic())))),
        "delivery": "unknown" if job.state == "delivery_unknown" else "sent",
        "preview": preview,
    }
