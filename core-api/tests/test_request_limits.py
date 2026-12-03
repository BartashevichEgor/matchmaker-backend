import asyncio

from app.core.request_limits import RequestBodyLimitMiddleware


def test_request_body_limit_rejects_chunked_payload():
    sent = []
    messages = iter(
        (
            {"type": "http.request", "body": b"123", "more_body": True},
            {"type": "http.request", "body": b"456", "more_body": False},
        )
    )

    async def receive():
        return next(messages)

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        while (await receive()).get("more_body", False):
            pass

    asyncio.run(RequestBodyLimitMiddleware(app, max_bytes=5)({"type": "http", "headers": []}, receive, send))

    assert sent[0]["status"] == 413


def test_route_limit_only_increases_profile_photo_upload_budget():
    async def run(scope):
        sent = []
        messages = iter(({"type": "http.request", "body": b"123456", "more_body": False},))

        async def receive():
            return next(messages)

        async def send(message):
            sent.append(message)

        async def app(scope, receive, send):
            await receive()
            await send({"type": "http.response.start", "status": 200, "headers": []})

        await RequestBodyLimitMiddleware(
            app,
            max_bytes=5,
            route_limits={("PUT", "/api/v1/profiles/me/avatar"): 10},
        )(scope, receive, send)
        return sent

    photo = asyncio.run(
        run({"type": "http", "method": "PUT", "path": "/api/v1/profiles/me/avatar", "headers": []})
    )
    other = asyncio.run(run({"type": "http", "method": "POST", "path": "/api/v1/auth/login", "headers": []}))
    assert photo[0]["status"] == 200
    assert other[0]["status"] == 413
