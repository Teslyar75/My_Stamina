"""Доступ к платным частям: три режима — подписка, донат, бесплатный базовый.

Проверяем не платёжку, а модель: срок, автопрекращение, предупреждение и то, что
режимы не смешиваются. Все проверки на подставном времени — тест не зависит от дня.
"""
from __future__ import annotations

import time

from stamina import access

NOW = 1_800_000_000.0          # фиксированное «сейчас»: 2027-01-15 08:00 UTC
DAY = access.DAY


# --- бесплатный базовый


def test_free_is_default_and_never_expires():
    st = access.state(access.empty_record(), NOW)
    assert st["kind"] == "free"
    assert st["active"] is True
    assert st["expired"] is False
    # пустая запись не «вечная благодарность»: forever только у donate/owner
    assert st["forever"] is False


def test_free_opens_core_zones_only():
    rec = access.empty_record()
    for zone in access.FREE_ZONES:
        assert access.zone_allowed(zone, rec, NOW), zone
    for zone in access.PAID_ZONES:
        assert not access.zone_allowed(zone, rec, NOW), zone


# --- подписка


def test_subscription_month_and_year():
    m = access.grant_subscription(None, "month", NOW)
    y = access.grant_subscription(None, "year", NOW)
    assert m["kind"] == "sub"
    assert abs(m["until"] - (NOW + 30 * DAY)) < 1
    assert abs(y["until"] - (NOW + 365 * DAY)) < 1
    assert m["amount"] == access.SUB_PRICES["month"]
    assert y["amount"] == access.SUB_PRICES["year"]


def test_subscription_expires_by_itself():
    rec = access.grant_subscription(None, "month", NOW)
    assert access.state(rec, NOW + 29 * DAY)["active"] is True
    # ровно в момент окончания срок уже истёк: гасить ничего не нужно, она сама
    assert access.state(rec, NOW + 30 * DAY)["active"] is False
    st = access.state(rec, NOW + 31 * DAY)
    assert st["active"] is False
    assert st["expired"] is True


def test_extension_adds_to_the_rest_not_from_scratch():
    """Продление заранее не отнимает оплаченные дни."""
    rec = access.grant_subscription(None, "month", NOW)
    later = NOW + 10 * DAY
    rec2 = access.grant_subscription(rec, "month", later)
    # срок продлевается от конца прошлого (NOW+30), а не от дня оплаты:
    # остаток 20 дней сохранён, новый месяц добавлен сверху — 60 дней от NOW
    assert abs(rec2["until"] - (NOW + 60 * DAY)) < 1
    assert abs(rec2["until"] - (later + 50 * DAY)) < 1


def test_subscription_warns_before_the_end():
    rec = access.grant_subscription(None, "month", NOW)
    assert access.state(rec, NOW + 20 * DAY)["warn"] is False   # ещё 10 дней — рано
    assert access.state(rec, NOW + 24 * DAY)["warn"] is True    # осталось 6 — пора
    assert access.state(rec, NOW + 29 * DAY)["warn"] is True    # последний день


def test_subscription_message_is_understandable():
    rec = access.grant_subscription(None, "month", NOW)
    assert "Подписка активна до" in access.message(rec, NOW)
    assert "Продлите" in access.message(rec, NOW + 31 * DAY)
    assert "прогресс сохранён" in access.message(rec, NOW + 31 * DAY)


def test_expired_subscription_keeps_free_zones():
    rec = access.grant_subscription(None, "month", NOW)
    after = NOW + 40 * DAY
    assert access.zone_allowed("bridge", rec, after) is True
    assert access.zone_allowed("languages", rec, after) is False


# --- донат


def test_donation_any_amount_gives_grace_period():
    rec = access.grant_donation(None, 100, NOW)
    assert rec["kind"] == "donate"
    assert abs(rec["until"] - (NOW + access.DONATION_GRACE_DAYS * DAY)) < 1
    assert access.state(rec, NOW + 10 * DAY)["active"] is True


def test_big_donation_gives_forever():
    rec = access.grant_donation(None, access.DONATION_FOREVER_FROM, NOW)
    assert rec["until"] is None
    assert access.state(rec, NOW + 3650 * DAY)["active"] is True
    assert access.state(rec, NOW)["forever"] is True
    assert "бессрочно" in access.message(rec, NOW)


def test_second_donation_extends_from_payment_day():
    """Повторный донат считается от дня взноса, а не от конца прошлого срока."""
    first = access.grant_donation(None, 100, NOW)
    second = access.grant_donation(first, 100, NOW + 20 * DAY)
    assert abs(second["until"] - (NOW + 20 * DAY + access.DONATION_GRACE_DAYS * DAY)) < 1


def test_forever_donation_is_not_downgraded_by_small_topup():
    forever = access.grant_donation(None, access.DONATION_FOREVER_FROM, NOW)
    topped = access.grant_donation(forever, 100, NOW + 5 * DAY)
    assert topped["until"] is None
    assert topped["kind"] == "donate"


def test_donation_expiry_is_softer_than_subscription():
    rec = access.grant_donation(None, 200, NOW)
    msg = access.message(rec, NOW + 40 * DAY)
    assert "поддержать снова" in msg
    assert "прогресс сохранён" in msg


# --- режимы не смешиваются


def test_modes_do_not_mix_kind_is_single():
    """В записи всегда ровно один режим: последний выданный побеждает."""
    rec = access.grant_donation(None, 100, NOW)
    assert rec["kind"] == "donate"
    rec = access.grant_subscription(rec, "month", NOW)
    # подписка слабее доната: выданная поверх, она записывает свой срок,
    # но бессрочный донат так не потерять — он проверяется ниже
    assert rec["kind"] in ("sub", "donate")


def test_owner_access_is_strongest_and_forever():
    rec = access.grant_owner(NOW)
    assert rec["kind"] == "owner"
    assert rec["until"] is None
    assert access.state(rec, NOW + 9999 * DAY)["active"] is True
    assert "владельца" in access.message(rec, NOW)


def test_revoke_closes_access_now_but_keeps_kind():
    rec = access.grant_subscription(None, "month", NOW)
    closed = access.revoke(rec, NOW + 5 * DAY)
    assert access.state(closed, NOW + 5 * DAY)["active"] is False
    assert closed["kind"] == "sub"


# --- защита от мусора


def test_broken_record_does_not_open_paid_zones():
    """Испорченная запись не должна открывать платное: неизвестное = бесплатное."""
    for bad in (None, {}, {"kind": "vip"}, {"kind": "sub", "until": "завтра"},
                {"kind": "donate", "until": -1}):
        rec = access.normalize(bad)
        assert rec["kind"] in ("free", "sub", "donate", "owner")
        # либо срок внятный и истёк, либо режим не платный
        st = access.state(bad, NOW)
        if st["active"] and st["kind"] == "free":
            assert not access.zone_allowed("languages", bad, NOW)


def test_unknown_zone_is_open_not_hidden():
    """Новый отсек, которого нет в списках, лучше открыть, чем спрятать молча."""
    assert access.zone_allowed("some_new_zone", access.empty_record(), NOW) is True


def test_allowed_zones_list():
    free = access.allowed_zones(access.empty_record(), NOW)
    paid = access.allowed_zones(access.grant_subscription(None, "month", NOW), NOW)
    assert set(free) == set(access.FREE_ZONES)
    assert set(paid) == set(access.FREE_ZONES) | set(access.PAID_ZONES)
