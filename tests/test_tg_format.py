"""Модель пишет разбор в markdown, Telegram без parse_mode показывает его как есть.
Отзыв пользователя 11.12.2026: «звёздочки, решёточки, вся эта хуйня» — так выглядели
123 из 137 сохранённых разборов. Бот переводит markdown в HTML Telegram перед отправкой."""
import bot

SCREEN = (
    "Три разных по природе бизнеса: **пиццерия** (физический, операционный), "
    "**агентство** (услуги, проектный).\n\n---\n\n## Возможные механизмы\n\n"
    "**Гипотеза 1. Узкое место — не деньги, а внимание.** *(Systems Thinking)*\n"
    "- первый пункт\n* второй пункт"
)


def test_no_markdown_symbols_reach_the_screen():
    html = bot._md_to_tg_html(SCREEN)
    for raw in ("**", "## ", "---", "*(", "- первый", "* второй"):
        assert raw not in html, raw
    assert "<b>пиццерия</b>" in html
    assert "<b>Возможные механизмы</b>" in html
    assert "<i>(Systems Thinking)</i>" in html
    assert "• первый пункт" in html and "• второй пункт" in html


def test_user_angle_brackets_are_escaped():
    assert bot._md_to_tg_html("a < b & c > d") == "a &lt; b &amp; c &gt; d"


def test_lone_asterisk_and_arithmetic_untouched():
    assert bot._md_to_tg_html("2 * 3 = 6") == "2 * 3 = 6"


async def test_send_text_uses_html(monkeypatch):
    sent = []

    async def tg(client, method, **p):
        sent.append(p)
        return {"ok": True, "result": {"message_id": 1}}
    monkeypatch.setattr(bot, "_tg", tg)
    await bot._send_text(None, 1, "**да**")
    assert sent == [{"chat_id": 1, "text": "<b>да</b>", "parse_mode": "HTML"}]


async def test_falls_back_to_plain_text_if_telegram_rejects_markup(monkeypatch):
    sent = []

    async def tg(client, method, **p):
        sent.append(p)
        if p.get("parse_mode"):
            return {"ok": False, "description": "Bad Request: can't parse entities"}
        return {"ok": True, "result": {"message_id": 1}}
    monkeypatch.setattr(bot, "_tg", tg)
    kb = {"inline_keyboard": []}
    await bot._send_text(None, 1, "**да** и ## нет", reply_markup=kb)
    assert sent[-1] == {"chat_id": 1, "text": "да и ## нет", "reply_markup": kb}, (
        "запасной путь — текст без звёздочек и с той же клавиатурой")
