import pytest

pytest.importorskip("stellar_sdk")
from stellar_sdk import Keypair, TransactionEnvelope

from build_tx import TESTNET_PASSPHRASE, build_split_transaction, describe
from split import plan_split


def preset():
    plan = plan_split(100, [
        {"label": "Freelancer A", "percent": 50, "account_exists": True},
        {"label": "Freelancer B", "percent": 30, "account_exists": True},
        {"label": "Freelancer C", "percent": 20, "account_exists": False},
    ])
    payer = Keypair.random()
    destinations = [Keypair.random().public_key for _ in range(3)]
    return plan, payer, destinations


def test_one_atomic_transaction_three_branches():
    plan, payer, destinations = preset()
    envelope = build_split_transaction(plan, destinations,
                                       payer.public_key, sequence=7)
    envelope.sign(payer)
    summary = describe(envelope)
    assert summary["signed"] is True
    assert [op["type"] for op in summary["operations"]] == [
        "Payment", "Payment", "CreateAccount"]
    assert [op["amount_xlm"] for op in summary["operations"]] == [
        "50", "30", "20"]
    assert [op["destination"] for op in summary["operations"]] == destinations


def test_xdr_roundtrip_keeps_every_branch():
    plan, payer, destinations = preset()
    envelope = build_split_transaction(plan, destinations,
                                       payer.public_key, sequence=7)
    envelope.sign(payer)
    decoded = TransactionEnvelope.from_xdr(envelope.to_xdr(),
                                           TESTNET_PASSPHRASE)
    assert decoded.hash().hex() == envelope.hash().hex()
    assert len(decoded.transaction.operations) == 3
    assert len(decoded.signatures) == 1
