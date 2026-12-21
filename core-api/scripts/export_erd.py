"""Render the SQLAlchemy and chat SQL schemas as a standalone SVG ER diagram."""

from __future__ import annotations

import sys
from html import escape
from pathlib import Path

from sqlalchemy import UniqueConstraint

CORE_API = Path(__file__).resolve().parents[1]
ROOT = CORE_API.parent
sys.path.insert(0, str(CORE_API))

from app.models import Base  # noqa: E402


def render() -> Path:
    tables = list(Base.metadata.sorted_tables)
    cols = 4
    card_w = 410
    x_gap = 455
    row_gap = 320
    top = 120
    positions = {
        table.name: ((i % cols) * x_gap + 50, (i // cols) * row_gap + top) for i, table in enumerate(tables)
    }
    chat_top = top + ((len(tables) + cols - 1) // cols) * row_gap + 70
    chat_tables = {
        "conversation": (100, chat_top),
        "message": (700, chat_top),
        "conversation_read_state": (1300, chat_top),
    }
    height = chat_top + 340
    width = 1900
    output = ROOT / "docs" / "uml" / "schema.svg"

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#17090d"/>',
        "<style>text{font-family:Segoe UI,Arial,sans-serif}.title{font-size:30px;font-weight:700;fill:#f6e5ad}.subtitle{font-size:15px;fill:#d7bca2}.section{font-size:20px;font-weight:700;fill:#f6e5ad}.table{fill:#fff6de;stroke:#e6c46f;stroke-width:2}.head{fill:#790b18}.name{font-size:16px;font-weight:700;fill:#fff6de}.field{font-family:Consolas,monospace;font-size:12px;fill:#342024}.edge{fill:none;stroke:#d69c63;stroke-width:1.6;opacity:.72}</style>",
        '<text x="50" y="48" class="title">MATCHMAKER · ER diagram</text>',
        '<text x="50" y="76" class="subtitle">Core API schema from SQLAlchemy metadata; chat schema from its SQL migration. Separate databases; cross-database IDs are not foreign keys.</text>',
        '<text x="50" y="106" class="section">Core API database · PostgreSQL</text>',
    ]

    def type_name(column) -> str:
        return str(column.type).lower().replace("character varying", "varchar")

    # Draw SQLAlchemy FK relationships behind the tables.
    for table in tables:
        sx, sy = positions[table.name]
        for fk in table.foreign_keys:
            target = fk.column.table.name
            if target not in positions:
                continue
            tx, ty = positions[target]
            start_x = sx + card_w / 2
            start_y = sy + 190
            end_x = tx + card_w / 2
            end_y = ty + 5
            mid_y = (start_y + end_y) / 2
            svg.append(
                f'<path class="edge" d="M {start_x} {start_y} L {start_x} {mid_y} L {end_x} {mid_y} L {end_x} {end_y}"/>'
            )

    def draw_table(name: str, x: int, y: int, fields: list[str], suffix: str = "") -> None:
        line_h = 19
        h = 40 + len(fields) * line_h + 10
        svg.append(f'<rect class="table" x="{x}" y="{y}" width="{card_w}" height="{h}" rx="9"/>')
        svg.append(
            f'<path class="head" d="M {x + 9} {y} h {card_w - 18} a 9 9 0 0 1 9 9 v 31 h {-card_w} v -31 a 9 9 0 0 1 9 -9"/>'
        )
        svg.append(f'<text class="name" x="{x + 15}" y="{y + 25}">{escape(name)}{escape(suffix)}</text>')
        for index, field in enumerate(fields):
            shown = field if len(field) <= 57 else field[:54] + "..."
            svg.append(
                f'<text class="field" x="{x + 14}" y="{y + 58 + index * line_h}">{escape(shown)}</text>'
            )

    for table in tables:
        x, y = positions[table.name]
        fields = []
        pk_names = {column.name for column in table.primary_key.columns}
        unique_names = {
            column.name
            for constraint in table.constraints
            if isinstance(constraint, UniqueConstraint) and len(constraint.columns) == 1
            for column in constraint.columns
        }
        unique_names.update(
            column.name
            for index in table.indexes
            if index.unique and len(index.columns) == 1
            for column in index.columns
        )
        for column in table.columns:
            tags = []
            if column.name in pk_names:
                tags.append("PK")
            if column.foreign_keys:
                tags.append("FK")
            if column.unique or column.name in unique_names:
                tags.append("UQ")
            optional = "?" if column.nullable else ""
            tag = f" [{','.join(tags)}]" if tags else ""
            fields.append(f"{column.name}: {type_name(column)}{optional}{tag}")
        draw_table(table.name, x, y, fields)

    svg.append(
        f'<text x="50" y="{chat_top - 26}" class="section">Chat service database · separate PostgreSQL database</text>'
    )
    chat_fields = {
        "conversation": ["id: text [PK]", "match_id: bigint [unique, external]", "created_at: timestamptz"],
        "message": [
            "id: bigserial [PK]",
            "conversation_id: text [FK]",
            "sender_user_id: bigint [external]",
            "client_message_id: varchar(128)",
            "body: varchar(4000)",
            "created_at: timestamptz",
            "UQ(sender_user_id, client_message_id)",
        ],
        "conversation_read_state": [
            "conversation_id: text [PK,FK]",
            "user_id: bigint [PK, external]",
            "last_read_message_id: bigint [FK]",
            "last_read_at: timestamptz",
        ],
    }
    for name, (x, y) in chat_tables.items():
        draw_table(name, x, y, chat_fields[name])
    y = chat_top + 240
    svg.append(
        f'<text x="100" y="{y}" class="subtitle">match_id and user_id refer to core-api records and are authorization-checked over HTTP; no cross-database foreign key exists.</text>'
    )
    svg.append("</svg>")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(svg), encoding="utf-8")
    return output


if __name__ == "__main__":
    print(render())
