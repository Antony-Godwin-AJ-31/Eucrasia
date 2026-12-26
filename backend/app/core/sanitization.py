import re
import json
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

MAX_PAYLOAD_SIZE = 10 * 1024 * 1024  # 10 MB limit for all requests (allows 5MB PDFs)

def sanitize_string(text: str) -> str:
    if not isinstance(text, str):
        return text
    # Remove HTML/XML tags
    clean = re.sub(r'<[^>]*>', '', text)
    # Remove potential javascript: or vbscript: URIs if any
    clean = re.sub(r'(?i)(javascript|vbscript|data):', '', clean)
    return clean.strip()

def sanitize_payload(data):
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, str):
                data[k] = sanitize_string(v)
            elif isinstance(v, (dict, list)):
                sanitize_payload(v)
    elif isinstance(data, list):
        for i, item in enumerate(data):
            if isinstance(item, str):
                data[i] = sanitize_string(item)
            elif isinstance(item, (dict, list)):
                sanitize_payload(item)
    return data

class SecuritySanitizationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. Reject oversized payloads (Checking header as first line of defense)
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_PAYLOAD_SIZE:
            return JSONResponse(
                status_code=413,
                content={"error": "PayloadTooLarge", "detail": "Request body exceeds the maximum allowed size of 10MB", "code": "payload_too_large"}
            )
            
        # 2. Sanitize and reject malformed JSON
        if request.method in ["POST", "PUT", "PATCH"] and "application/json" in request.headers.get("content-type", ""):
            try:
                body_bytes = await request.body()
                if body_bytes:
                    # Double check actual read size
                    if len(body_bytes) > MAX_PAYLOAD_SIZE:
                        return JSONResponse(
                            status_code=413,
                            content={"error": "PayloadTooLarge", "detail": "Request body exceeds the maximum allowed size of 10MB", "code": "payload_too_large"}
                        )
                        
                    body_str = body_bytes.decode('utf-8')
                    body_json = json.loads(body_str)
                    
                    sanitized_json = sanitize_payload(body_json)
                    new_body = json.dumps(sanitized_json).encode('utf-8')
                    
                    # Override both the receive stream and the cached body
                    async def receive():
                        return {"type": "http.request", "body": new_body}
                    request._receive = receive
                    # FastAPI caches the body in _body, we must overwrite it
                    request.scope["_body"] = new_body
                    if hasattr(request, "_body"):
                        request._body = new_body
            except json.JSONDecodeError:
                return JSONResponse(
                    status_code=422,
                    content={"error": "ValidationError", "detail": "Malformed JSON payload", "code": "validation_error"}
                )
            except UnicodeDecodeError:
                return JSONResponse(
                    status_code=422,
                    content={"error": "ValidationError", "detail": "Invalid encoding. Expected UTF-8", "code": "validation_error"}
                )
            except Exception as e:
                # Log unexpected errors but don't crash
                import structlog
                logger = structlog.get_logger()
                logger.error(f"Sanitization error: {e}")

        return await call_next(request)
