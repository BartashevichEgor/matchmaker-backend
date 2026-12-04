from dataclasses import dataclass
from html import escape
from string import Template

from app.core.config import ROOT

TEMPLATE_DIR = ROOT / "app" / "templates" / "email"


@dataclass(frozen=True)
class RenderedEmail:
    subject: str
    plain: str
    html: str


def _html(name: str, values: dict[str, str]) -> str:
    source = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    safe_values = {key: escape(value, quote=True) for key, value in values.items()}
    return Template(source).substitute(safe_values)


def verification_email(code: str) -> RenderedEmail:
    plain = (
        "Matchmaker\n"
        f"Код подтверждения: {code}\n"
        "Код действует 10 минут.\n"
    )
    return RenderedEmail(
        subject="Код подтверждения Matchmaker",
        plain=plain,
        html=_html("verification.html", {"code": code}),
    )


def password_reset_email(email: str, code: str) -> RenderedEmail:
    plain = f"Matchmaker\nPurpose: reset\nCode: {code}\nCode expires in 10 minutes.\nAccount: {email}\n"
    return RenderedEmail(
        subject="Reset your Matchmaker password",
        plain=plain,
        html=_html("password_reset.html", {"code": code}),
    )
