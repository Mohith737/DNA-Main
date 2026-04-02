"""
Security middleware for FastAPI application.

This module demonstrates production security practices for interns:
- Security headers to protect against common vulnerabilities
- Proper header configuration for different security threats
- HTTPS enforcement when running in production
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Adds security headers to all HTTP responses.

    Headers added:
    - X-Content-Type-Options: nosniff
      Prevents MIME type sniffing attacks. Tells browsers to trust the
      Content-Type header and not guess the MIME type from the content.

    - X-Frame-Options: DENY
      Prevents clickjacking attacks by preventing the page from being
      displayed in a frame/iframe on other sites.

    - X-XSS-Protection: 1; mode=block
      Enables XSS (Cross-Site Scripting) protection in older browsers.
      Tells browser to block page if XSS attack is detected.

    - Strict-Transport-Security: max-age=31536000; includeSubDomains
      (HTTPS only) Enforces HTTPS for all future requests to this domain
      for the next year (31536000 seconds). Only added when using HTTPS.
    """

    # Dev-only paths where we skip CSP entirely.
    # /docs and /openapi.json only exist in development (see main.py)
    # and Swagger UI requires inline scripts, CDN assets, etc.
    _DOCS_PATHS = {"/docs", "/openapi.json"}

    _DEFAULT_CSP = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self' data:; "
        "connect-src 'self'"
    )

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Add security headers to response."""
        response = await call_next(request)

        is_docs = request.url.path in self._DOCS_PATHS

        # Prevent MIME sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # XSS protection for older browsers
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Content Security Policy: skip for dev-only Swagger UI pages
        if not is_docs:
            response.headers["Content-Security-Policy"] = self._DEFAULT_CSP

        # HSTS: Only add over HTTPS to avoid browser warnings
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response
