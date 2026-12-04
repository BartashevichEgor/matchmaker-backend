"""Export the runtime FastAPI contract to the repository's versioned YAML."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

CORE_API = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = CORE_API.parent
sys.path.insert(0, str(CORE_API))

from app.main import app  # noqa: E402


def export() -> Path:
    schema = app.openapi()
    # Keep one stable server prefix in the static contract rather than copying
    # FastAPI's full route prefix into every path.
    paths = schema.get("paths", {})
    for path in list(paths):
        if path.startswith("/api/v1/"):
            paths[path.removeprefix("/api/v1")] = paths.pop(path)

    schema["servers"] = [{"url": "/api/v1", "description": "Core API base path"}]
    for path in ("/health", "/api/health", "/ping"):
        if path in paths:
            for operation in paths[path].values():
                if isinstance(operation, dict) and "responses" in operation:
                    operation["servers"] = [
                        {"url": "/", "description": "Health endpoints are outside /api/v1"}
                    ]
    components = schema.setdefault("components", {})
    schemas = components.setdefault("schemas", {})
    schemas["ApiError"] = {
        "type": "object",
        "properties": {
            "detail": {
                "description": "HTTP error detail; may be a message or structured data.",
                "oneOf": [
                    {"type": "string"},
                    {"type": "object", "additionalProperties": True},
                    {"type": "array", "items": {"type": "object", "additionalProperties": True}},
                ],
            },
            "request_id": {"type": "string", "description": "Present for unexpected server errors."},
        },
        "required": ["detail"],
    }
    schemas["ValidationErrorItem"] = {
        "type": "object",
        "properties": {
            "loc": {"type": "array", "items": {"oneOf": [{"type": "string"}, {"type": "integer"}]}},
            "msg": {"type": "string"},
            "type": {"type": "string"},
        },
        "required": ["loc", "msg", "type"],
    }
    schemas["ValidationErrorResponse"] = {
        "type": "object",
        "properties": {
            "detail": {"type": "array", "items": {"$ref": "#/components/schemas/ValidationErrorItem"}}
        },
        "required": ["detail"],
    }
    schemas["RateLimitError"] = {
        "type": "object",
        "properties": {"error": {"type": "string", "enum": ["rate_limited"]}},
        "required": ["error"],
    }

    def response(ref: str, description: str) -> dict:
        examples = {
            "ApiError": {"summary": "Общая ошибка API", "value": {"detail": "Resource not found"}},
            "ValidationErrorResponse": {
                "summary": "Ошибка валидации",
                "value": {
                    "detail": [{"loc": ["body", "email"], "msg": "Invalid email", "type": "value_error"}]
                },
            },
            "RateLimitError": {"summary": "Лимит запросов", "value": {"error": "rate_limited"}},
        }
        return {
            "description": description,
            "content": {
                "application/json": {
                    "schema": {"$ref": f"#/components/schemas/{ref}"},
                    "examples": {"example": examples[ref]},
                }
            },
        }

    for path, path_item in paths.items():
        for method, operation in path_item.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            responses = operation.setdefault("responses", {})
            responses.setdefault("500", response("ApiError", "Unexpected server error."))
            if operation.get("security"):
                responses.setdefault("401", response("ApiError", "Missing or invalid access token."))
                responses.setdefault("403", response("ApiError", "The authenticated user lacks permission."))
            if "{" in path:
                responses.setdefault("404", response("ApiError", "The requested resource was not found."))
            if "auth/" in path or "/swipe" in path:
                responses.setdefault("429", response("RateLimitError", "Too many requests."))
            if "422" in responses:
                responses["422"]["content"]["application/json"]["schema"] = {
                    "$ref": "#/components/schemas/ValidationErrorResponse"
                }
                responses["422"]["content"]["application/json"]["examples"] = {
                    "invalidInput": {
                        "summary": "Одно из полей не прошло проверку",
                        "value": {
                            "detail": [
                                {"loc": ["body", "email"], "msg": "Invalid email", "type": "value_error"}
                            ]
                        },
                    }
                }

            request_examples = {
                ("/auth/register", "post"): {
                    "username": "demo_user",
                    "email": "demo@example.com",
                    "password": "ExamplePass123!",
                    "password_confirm": "ExamplePass123!",
                    "mode": "developer",
                },
                ("/auth/login", "post"): {"email": "demo@example.com", "password": "ExamplePass123!"},
                ("/profiles/me", "patch"): {
                    "first_name": "Demo",
                    "last_name": "Developer",
                    "bio": "Ищу команду для проекта",
                    "role_id": 1,
                    "visibility": "published",
                    "work_format": "remote",
                },
                ("/projects", "post"): {
                    "title": "Demo project",
                    "description": "Ищем разработчика для учебного проекта.",
                    "skills": [{"skill_id": 1, "weight": 3}],
                    "role_ids": [1],
                    "kind": "project",
                    "work_format": "remote",
                    "commitment": "flexible",
                    "visibility": "published",
                },
            }
            example = request_examples.get((path, method.lower()))
            if example and operation.get("requestBody"):
                media = operation["requestBody"].setdefault("content", {}).get("application/json")
                if media is not None:
                    media["example"] = example

    output = REPOSITORY_ROOT / "api" / "openapi.yaml"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(yaml.safe_dump(schema, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return output


if __name__ == "__main__":
    print(export())
