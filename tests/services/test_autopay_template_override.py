"""Шаблон уведомления об автоплатеже из админки: подмена целиком и откат."""

from __future__ import annotations

import pytest

from app.localization.texts import get_texts
from app.services.monitoring_service import compose_autopay_success_text


def test_admin_template_replaces_the_whole_message():
    texts = get_texts('ru')
    text = compose_autopay_success_text(
        texts,
        days=30,
        amount_kopeks=52_000,
        balance_kopeks=20_734,
        tariff_label=' «Полный доступ»',
        template_override=' autopay ok {days} {amount} {balance} {tariff} {topup_url} ',
        topup_url='https://dash.example/balance/top-up',
    )
    assert text.strip().startswith('autopay ok')
    assert '30' in text
    assert '520' in text
    assert '207,34' in text or '207.34' in text or '207' in text
    assert '«Полный доступ»' in text
    assert 'https://dash.example/balance/top-up' in text
    # Подменный шаблон вытесняет и стандартную строку баланса
    assert 'Текущий баланс:' not in text


def test_broken_template_falls_back_to_translation():
    texts = get_texts('ru')
    text = compose_autopay_success_text(
        texts,
        days=30,
        amount_kopeks=52_000,
        balance_kopeks=20_734,
        template_override='сломано {unknown_placeholder}',
    )
    assert 'Автоплатеж выполнен' in text or 'Автоплатёж выполнен' in text
    assert 'Текущий баланс:' in text


def test_default_message_keeps_balance_line_and_skips_empty_link():
    texts = get_texts('ru')
    text = compose_autopay_success_text(
        texts,
        days=30,
        amount_kopeks=52_000,
        balance_kopeks=20_734,
    )
    assert 'Текущий баланс:' in text
    assert 'Пополнить баланс' not in text


@pytest.mark.parametrize('bad', ['{!r}', '{days', '{0}'])
def test_format_errors_fall_back(bad):
    texts = get_texts('ru')
    text = compose_autopay_success_text(
        texts,
        days=30,
        amount_kopeks=100,
        balance_kopeks=0,
        template_override=f'bad {bad}',
    )
    assert 'bad' not in text
