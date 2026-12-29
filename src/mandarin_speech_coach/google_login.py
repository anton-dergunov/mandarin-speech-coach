"""Who asks Google: one account and one project, named in the environment, and never another.

    SPEECH_COACH_GOOGLE_ACCOUNT      the account, an address
    SPEECH_COACH_GOOGLE_PROJECT      the project that pays
    GOOGLE_APPLICATION_CREDENTIALS   the login file of exactly this account

A computer often has several logins, and Google's own libraries take whichever they find. Here the
file has to be named, and account and project have to fit it, before anything is sent.
"""

import os
import threading
from pathlib import Path
from typing import Any

from mandarin_speech_coach.errors import VoiceError

TOKEN_INFO = "https://oauth2.googleapis.com/tokeninfo"
ACCOUNT, PROJECT = "SPEECH_COACH_GOOGLE_ACCOUNT", "SPEECH_COACH_GOOGLE_PROJECT"
FILE = "GOOGLE_APPLICATION_CREDENTIALS"
_ALSO = {
    "GOOGLE_CLOUD_PROJECT": PROJECT,
    "CLOUDSDK_CORE_PROJECT": PROJECT,
    "CLOUDSDK_CORE_ACCOUNT": ACCOUNT,
}
"""Other programs take these from the shell. If they disagree, somebody means another login."""


class GoogleLogin:
    """Checked before its first use. Without a network it is checked again next time."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._checked: Any = None

    @staticmethod
    def problem() -> str | None:
        """What is missing or contradicts itself, without asking Google."""
        missing = [one for one in (ACCOUNT, PROJECT, FILE) if not os.environ.get(one)]
        if missing:
            return f"{', '.join(missing)} not set"
        for name, ours in _ALSO.items():
            if os.environ.get(name, os.environ[ours]) != os.environ[ours]:
                return f"{name} differs from {ours}"
        if not _file().is_file():
            return f"{FILE} names no file"
        return None

    def headers(self) -> dict[str, str]:
        """For a request, or a ``VoiceError`` that says why nothing may be sent."""
        if problem := self.problem():
            raise VoiceError(f"Google is not asked: {problem}.")
        from google.auth.exceptions import GoogleAuthError
        from google.auth.transport.requests import Request

        with self._lock:
            credentials = self._checked or self._load()
            try:
                if not credentials.valid:
                    credentials.refresh(Request())
            except GoogleAuthError as error:
                raise VoiceError(
                    "The Google login does not work: no network, or it has expired. Then sign in "
                    f"again with `gcloud auth application-default login` and save it to {FILE}."
                ) from error
            if self._checked is None:
                if _account_of(credentials.token) != os.environ[ACCOUNT]:
                    raise VoiceError(f"Google is not asked: {FILE} is not a login of {ACCOUNT}.")
                self._checked = credentials
        return {
            "Authorization": f"Bearer {credentials.token}",
            "x-goog-user-project": os.environ[PROJECT],
        }

    @staticmethod
    def _load() -> Any:
        import google.auth
        from google.auth.exceptions import GoogleAuthError

        try:
            credentials, _ = google.auth.load_credentials_from_file(str(_file()))
        except GoogleAuthError as error:
            raise VoiceError(f"Google is not asked: {FILE} cannot be read.") from error
        if getattr(credentials, "quota_project_id", None) != os.environ[PROJECT]:
            raise VoiceError(f"Google is not asked: {FILE} would charge another project.")
        return credentials


def _file() -> Path:
    return Path(os.environ[FILE]).expanduser()


def _account_of(token: str) -> str | None:
    import httpx

    try:
        # In the body: an address ends up in logs.
        answer = httpx.post(TOKEN_INFO, data={"access_token": token}, timeout=20)
    except httpx.HTTPError as error:
        raise VoiceError("Google does not say whose login this is: no network.") from error
    return answer.json().get("email") if answer.is_success else None
