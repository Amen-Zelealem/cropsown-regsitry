from __future__ import annotations

import json
import logging
import threading
import time
from urllib import error, parse, request

logger = logging.getLogger(__name__)

# Fetch a new token this many seconds before the current one expires.
REFRESH_MARGIN_SECONDS = 60


class TokenError(RuntimeError):
    """No access token could be obtained."""


class TokenProvider:
    """Bearer token for the registry API.

    With token_url, client_id and client_secret it uses the OAuth2 client
    credentials grant of a Keycloak service account and renews the token before
    it expires, so a long-running consumer never sends an expired one.
    Otherwise it returns the fixed token it was given (a pasted login token
    expires, typically after 30 minutes).
    """

    def __init__(
        self,
        *,
        static_token: str | None = None,
        token_url: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        timeout_seconds: int = 15,
    ) -> None:
        self.static_token = static_token
        self.token_url = token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.timeout_seconds = timeout_seconds
        self._token: str | None = None
        self._expires_at = 0.0
        self._lock = threading.Lock()

    @property
    def renewable(self) -> bool:
        return bool(self.token_url and self.client_id and self.client_secret)

    @property
    def configured(self) -> bool:
        return self.renewable or bool(self.static_token)

    def token(self, *, force: bool = False) -> str:
        if not self.renewable:
            if not self.static_token:
                raise TokenError("no registry token: set registry_api.auth or IFARM_DIRECT_BEARER_TOKEN")
            return self.static_token
        with self._lock:
            if force or not self._token or time.time() >= self._expires_at - REFRESH_MARGIN_SECONDS:
                self._fetch()
            assert self._token is not None
            return self._token

    def _fetch(self) -> None:
        body = parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }
        ).encode("ascii")
        req = request.Request(
            self.token_url or "",
            data=body,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as resp:
                payload = json.loads(resp.read() or b"{}")
        except error.HTTPError as exc:
            # 400/401 here means a wrong client id or secret; the body names it.
            raise TokenError(f"token request refused HTTP {exc.code} by {self.token_url}") from exc
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise TokenError(f"token request failed for {self.token_url}: {exc}") from exc
        token = payload.get("access_token")
        if not token:
            raise TokenError(f"token response from {self.token_url} has no access_token")
        self._token = str(token)
        self._expires_at = time.time() + int(payload.get("expires_in") or 300)
        logger.info("registry token renewed client_id=%s expires_in=%ss", self.client_id, payload.get("expires_in"))
