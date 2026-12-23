from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
import requests
from sqlalchemy import select

from app.config import settings
from app.core import sslcommerz
from app.models import Contest, Notification, Payment, Registration, StudentProfile
from app.models.enums import NotificationType, RegistrationPaymentStatus
from tests.helpers import PAID, internal_contest


def test_payments(api, ids, new_session, client, monkeypatch):
    now = datetime.now(timezone.utc)

    class FakeResponse:
        def __init__(s, d):
            s.d = d

        def raise_for_status(s):
            pass

        def json(s):
            return s.d

    sent = []
    gateway_replies = {}
    down = {"post": None, "get": None}

    def post(url, timeout, data):
        if down["post"]:
            raise requests.ConnectionError("down")
        sent.append((url, data))
        return FakeResponse({"status": "SUCCESS", "GatewayPageURL": "https://pay/" + data["tran_id"]})

    def get(url, timeout, params):
        if down["get"]:
            raise requests.ConnectionError("down")
        return FakeResponse(gateway_replies.get(params["val_id"], {"status": "INVALID_TRANSACTION"}))

    monkeypatch.setattr(
        sslcommerz,
        "requests",
        type(
            "R",
            (),
            dict(
                post=staticmethod(post),
                get=staticmethod(get),
                RequestException=requests.RequestException,
                Response=requests.Response,
            ),
        ),
    )

    PAID_ONLINE = dict(fee_type="PAID", amount="200.00")
    NO_FORM = {"registration_form": {"fields": []}}

    create_contest = lambda t, **k: api(
        "POST", "/contests", 201, "adv", internal_contest(t, **{**NO_FORM, **k})
    )["id"]

    hybrid = create_contest("Hy", **PAID)
    online = create_contest("On", **PAID_ONLINE, payment_method="ONLINE")
    offline = create_contest("Of", **{**PAID, "payment_method": "OFFLINE"})
    free = create_contest("Fr")

    with new_session() as s:
        for w in ("s1", "s2"):
            s.scalar(select(StudentProfile).where(StudentProfile.user_id == ids[w])).codeforces_handle = (
                "h" + w
            )
        s.commit()

    for i in (hybrid, online, offline, free):
        api("POST", f"/contests/{i}/publish", 200)

    register = lambda i, w="s1": api("POST", f"/contests/{i}/registrations", 201, w, {"answers": []})["id"]

    hybrid_reg, online_reg, offline_reg, free_reg, hybrid_reg2 = (
        register(hybrid),
        register(online),
        register(offline),
        register(free),
        register(hybrid, "s2"),
    )

    pay_online = lambda r, want, w="s1": api("POST", f"/registrations/{r}/pay", want, w)
    pay_offline = lambda r, want, w="adv": api("POST", f"/registrations/{r}/payments/offline", want, w)

    def payment_status(r):
        with new_session() as s:
            return s.get(Registration, r).payment_status.value

    def payments(r):
        with new_session() as s:
            return [
                (p.method.value, p.status.value)
                for p in s.scalars(select(Payment).where(Payment.registration_id == r).order_by(Payment.id))
            ]

    def ipn(want, **f):
        r = client.post("/payments/sslcommerz/ipn", data=f)
        assert r.status_code == want, (f, r.status_code, r.text)

    pay_online(online_reg, 503)

    monkeypatch.setattr(settings, "sslcommerz_store_id", "store")
    monkeypatch.setattr(settings, "sslcommerz_store_password", "pw")

    pay_online(online_reg, 401, None)
    pay_online(online_reg, 403, "s2")
    pay_online(99, 404)
    pay_online(offline_reg, 409)
    pay_online(free_reg, 409)

    p = pay_online(online_reg, 200)
    online_id = p["transaction_id"]
    assert p["gateway_url"] == "https://pay/" + online_id and len(online_id) <= 30

    u, d = sent[0]
    assert (
        u == "https://sandbox.sslcommerz.com/gwprocess/v4/api.php"
        and d["total_amount"] == "200.00"
        and d["ipn_url"] == "http://localhost:8000/payments/sslcommerz/ipn"
    )

    assert payment_status(online_reg) == "UNPAID" and payments(online_reg) == [("ONLINE", "FAILED")]

    down["post"] = 1
    pay_online(online_reg, 502)
    down["post"] = None
    assert payments(online_reg) == [("ONLINE", "FAILED")] * 2

    # forged and wrong IPNs never mark paid
    valid_reply = {"status": "VALID", "tran_id": online_id, "amount": "200.00"}

    ipn(422, status="VALID")
    ipn(404, tran_id="nope", status="VALID", val_id="v")
    ipn(200, tran_id=online_id, status="FAILED", amount="")
    ipn(400, tran_id=online_id, status="VALID", val_id="fake", amount="200.00")

    gateway_replies["low"] = {**valid_reply, "amount": "1.00"}
    ipn(400, tran_id=online_id, status="VALID", val_id="low")
    gateway_replies["oth"] = {**valid_reply, "tran_id": "zzz"}
    ipn(400, tran_id=online_id, status="VALID", val_id="oth")
    gateway_replies["junk"] = {"status": "VALID", "tran_id": online_id, "amount": "abc"}
    ipn(502, tran_id=online_id, status="VALID", val_id="junk")

    assert (
        client.post("/payments/sslcommerz/ipn", json={"tran_id": online_id, "status": "VALID"}).status_code
        == 422
    )

    down["get"] = 1
    ipn(502, tran_id=online_id, status="VALID", val_id="good")
    down["get"] = None

    r = client.post(
        "/payments/sslcommerz/success",
        data={"tran_id": "a&b=c", "status": "VALID", "val_id": "good"},
        follow_redirects=False,
    )
    assert (
        r.status_code == 303
        and r.headers["location"] == settings.client_origin + "/payments/success?transaction_id=a%26b%3Dc"
    ), r.headers

    for z in ("fail", "cancel"):
        assert (
            client.post(
                "/payments/sslcommerz/" + z,
                data={"tran_id": online_id, "status": "FAILED"},
                follow_redirects=False,
            ).status_code
            == 303
        )

    assert (
        client.post("/payments/sslcommerz/zzz", data={"tran_id": online_id, "status": "F"}).status_code == 422
    )
    assert payment_status(online_reg) == "UNPAID"

    gateway_replies["good"] = valid_reply
    ipn(200, tran_id=online_id, status="VALID", val_id="good")
    assert payment_status(online_reg) == "PAID"
    ipn(200, tran_id=online_id, status="VALID", val_id="good")

    pay_online(online_reg, 409)
    api("POST", f"/registrations/{online_reg}/cancel", 409, "s1")

    def notes(w):
        with new_session() as s:
            return [
                n.message
                for n in s.scalars(
                    select(Notification).where(
                        Notification.recipient_id == ids[w],
                        Notification.type == NotificationType.PAYMENT_RECEIVED,
                    )
                )
            ]

    assert notes("s1") == ["Your payment for On was received"]

    # offline
    pay_offline(offline_reg, 401, None)
    pay_offline(offline_reg, 403, "s1")
    pay_offline(offline_reg, 403, "exe")
    pay_offline(online_reg, 409)
    pay_offline(free_reg, 409)
    pay_offline(99, 404)

    api(
        "POST",
        "/scopes",
        201,
        "adv",
        dict(user_id=ids["exe"], role="EXECUTIVE", target_type="CONTEST", target_id=offline),
    )

    z = pay_offline(offline_reg, 201, "exe")
    assert (
        z["marked_by"]["name"] == "exe"
        and z["amount"] == "200.00"
        and z["paid_at"]
        and z["transaction_id"] is None
    )
    pay_offline(offline_reg, 409)
    assert payment_status(offline_reg) == "PAID"

    undo_url = f"/payments/{z['id']}/undo"
    api("POST", undo_url, 401, None)
    api("POST", undo_url, 403, "s1")
    y = api("POST", undo_url, 200, "exe")
    assert y["status"] == "UNDONE" and y["undone_by"]["name"] == "exe" and y["undone_at"]
    api("POST", undo_url, 409)
    api("POST", "/payments/99/undo", 404)
    assert payment_status(offline_reg) == "UNPAID"
    pay_offline(offline_reg, 201)

    # undone online payment is not revived by a repeated IPN
    with new_session() as s:
        pid = s.scalar(select(Payment.id).where(Payment.transaction_id == online_id))

    api("POST", f"/payments/{pid}/undo", 200)
    ipn(200, tran_id=online_id, status="VALID", val_id="good")
    assert payment_status(online_reg) == "UNPAID"

    # hybrid: paid offline while an online payment is open -> both recorded, undoing one keeps it paid
    hybrid_id = pay_online(hybrid_reg, 200)["transaction_id"]
    o = pay_offline(hybrid_reg, 201)
    gateway_replies["g2"] = {**valid_reply, "tran_id": hybrid_id, "status": "VALIDATED"}
    ipn(200, tran_id=hybrid_id, status="VALID", val_id="g2")
    assert payments(hybrid_reg) == [("ONLINE", "SUCCESS"), ("OFFLINE", "SUCCESS")]

    api("POST", f"/payments/{o['id']}/undo", 200)
    assert payment_status(hybrid_reg) == "PAID"

    # paid after cancelling: money is recorded
    hybrid_id2 = pay_online(hybrid_reg2, 200, "s2")["transaction_id"]
    api("POST", f"/registrations/{hybrid_reg2}/cancel", 200, "s2")
    pay_online(hybrid_reg2, 409, "s2")
    pay_offline(hybrid_reg2, 409)
    gateway_replies["g3"] = {**valid_reply, "tran_id": hybrid_id2}
    ipn(200, tran_id=hybrid_id2, status="VALID", val_id="g3")
    assert payments(hybrid_reg2) == [("ONLINE", "SUCCESS")]

    assert (
        len(api("GET", f"/contests/{hybrid}/registrations?student_id=221s1", 200)["items"][0]["payments"])
        == 2
    )

    with new_session() as s:
        x = s.get(Contest, offline)
        x.payment_deadline = now - timedelta(hours=1)
        s.get(Registration, offline_reg).payment_status = RegistrationPaymentStatus.UNPAID
        s.get(Contest, online).end_time = now - timedelta(hours=1)
        s.commit()

    pay_offline(offline_reg, 409)
    pay_online(online_reg, 409)


def test_gateway_error_hides_the_store_password(monkeypatch):
    monkeypatch.setattr(settings, "sslcommerz_store_password", "TOPSECRET")
    monkeypatch.setattr(sslcommerz, "_BASE_URL", "http://127.0.0.1:9")
    with pytest.raises(sslcommerz.GatewayError) as error:
        sslcommerz.is_valid_payment("v", "t", Decimal(1))
    assert "TOPSECRET" not in str(error.value)
