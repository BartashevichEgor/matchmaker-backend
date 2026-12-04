from app.services.mail_templates import verification_email


def test_verification_email_contains_only_the_code():
    message = verification_email("123456")

    assert "123456" in message.plain
    assert "123456" in message.html
    assert "Confirm email" not in message.subject + message.plain + message.html
    assert "Verification link" not in message.plain
    assert "href=" not in message.html
    assert "token=" not in message.plain + message.html
