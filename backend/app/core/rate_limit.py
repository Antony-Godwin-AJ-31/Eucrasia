import time
from collections import defaultdict
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, default_limit=60, default_window=60):
        super().__init__(app)
        self.default_limit = default_limit
        self.default_window = default_window

        # Tiered limits for brute-force sensitive endpoints
        # Format: (method, prefix) -> (max_requests, window_in_seconds)
        self.tiered_rules = [
            # Auth & OTP endpoints (Strict brute-force prevention)
            ("POST", "/api/v1/auth/login", (5, 900)),          # 5 attempts per 15 min
            ("POST", "/api/v1/auth/google-login", (10, 900)),   # 10 attempts per 15 min
            ("POST", "/api/v1/auth/otp/request", (3, 300)),     # 3 requests per 5 min (prevents mail-bombing)
            ("POST", "/api/v1/auth/otp/verify", (5, 900)),      # 5 verification tries per 15 min
            ("POST", "/api/v1/auth/register", (3, 900)),        # 3 registrations per 15 min
            ("POST", "/api/v1/auth/refresh", (10, 60)),         # 10 refreshes per min
            
            # Super Admin & Sensitive Operations
            ("POST", "/api/v1/super-admin", (3, 300)),          # 3 attempts per 5 min
            
            # Delivery Partners
            ("POST", "/api/v1/delivery-partners/login", (5, 900)),
            ("POST", "/api/v1/delivery-partners/register", (3, 900)),
            
            # Session & Resource Creation
            ("POST", "/api/v1/session/init", (10, 60)),
            ("POST", "/api/v1/bookings", (5, 60)),
            ("POST", "/api/v1/pharmacy", (10, 60)),
        ]

        self.history = defaultdict(list)
        self.last_cleanup = time.time()

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "127.0.0.1"
        path = request.url.path
        method = request.method

        # Identify applicable limit rule (check tiered rules first)
        limit = self.default_limit
        window = self.default_window
        matched_rule_key = "default"

        for rule_method, rule_prefix, (r_limit, r_window) in self.tiered_rules:
            if method == rule_method and path.startswith(rule_prefix):
                limit = r_limit
                window = r_window
                matched_rule_key = f"{rule_method}:{rule_prefix}"
                break

        key = f"{client_ip}:{matched_rule_key}"
        now = time.time()

        # Global periodic cleanup every 5 minutes
        if now - self.last_cleanup > 300:
            self._cleanup(now)
            self.last_cleanup = now

        # Prune expired timestamps for this key
        self.history[key] = [t for t in self.history[key] if now - t < window]

        if len(self.history[key]) >= limit:
            retry_after = int(window - (now - self.history[key][0])) + 1
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(max(retry_after, 1))},
                content={
                    "error": "TooManyRequests",
                    "detail": f"Rate limit exceeded. Please wait {max(retry_after, 1)} seconds before trying again.",
                    "code": "rate_limit_exceeded"
                }
            )

        self.history[key].append(now)
        return await call_next(request)

    def _cleanup(self, now):
        keys_to_delete = []
        for k, timestamps in self.history.items():
            valid_timestamps = [t for t in timestamps if now - t < 900]
            if not valid_timestamps:
                keys_to_delete.append(k)
            else:
                self.history[k] = valid_timestamps
        for k in keys_to_delete:
            del self.history[k]
