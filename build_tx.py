"""Build one atomic Stellar split transaction from a Ranting plan.

The planner in split.py decides the branches. This module turns a plan into
a real Stellar transaction: a payment operation for each recipient who
already has an account, a create_account operation for each recipient who
does not, all in a single transaction. The ledger accepts every branch
together or none of them.

Building and signing are offline. Only submitting touches the network, and
that lives in submit_testnet.py behind an explicit approval flag.
"""
from stellar_sdk import Account, Asset, Keypair, Network, TransactionBuilder

from split import plan_split

TESTNET_PASSPHRASE = Network.TESTNET_NETWORK_PASSPHRASE
DEFAULT_MEMO = "Ranting payroll split"


def build_split_transaction(plan, destinations, source_public, sequence,
                            memo=DEFAULT_MEMO, base_fee=1000, timeout=180):
    """Return an unsigned TransactionEnvelope for a plan.

    plan: output of split.plan_split.
    destinations: recipient public keys, aligned with plan operations.
    sequence: the source account sequence before this transaction.
    """
    operations = plan["operations"]
    if len(destinations) != len(operations):
        raise ValueError("one destination per operation is required")
    account = Account(source_public, sequence)
    builder = TransactionBuilder(account, TESTNET_PASSPHRASE,
                                 base_fee=base_fee)
    if memo:
        builder.add_text_memo(memo)
    for op, destination in zip(operations, destinations):
        if op["op"] == "create_account":
            builder.append_create_account_op(
                destination=destination, starting_balance=op["amount_xlm"])
        elif op["op"] == "payment":
            builder.append_payment_op(
                destination=destination, asset=Asset.native(),
                amount=op["amount_xlm"])
        else:
            raise ValueError(f"unknown operation {op['op']!r}")
    builder.set_timeout(timeout)
    return builder.build()


def describe(envelope):
    """Plain summary of a built envelope, safe to publish."""
    tx = envelope.transaction
    ops = []
    for op in tx.operations:
        kind = type(op).__name__
        amount = getattr(op, "starting_balance", None) or getattr(
            op, "amount", None)
        destination = getattr(op.destination, "account_id", op.destination)
        ops.append({
            "type": kind,
            "destination": str(destination),
            "amount_xlm": str(amount),
        })
    return {
        "network": "stellar-testnet",
        "source": str(getattr(tx.source, "account_id", tx.source)),
        "sequence": tx.sequence,
        "fee_stroops": tx.fee,
        "memo": (tx.memo.memo_text.decode()
                 if isinstance(getattr(tx.memo, "memo_text", None), bytes)
                 else getattr(tx.memo, "memo_text", None)),
        "operations": ops,
        "signed": len(envelope.signatures) > 0,
        "tx_hash": envelope.hash().hex(),
    }


def preset_plan(total_xlm="100"):
    """The demo preset: one team lead, three freelancers, 50/30/20."""
    return plan_split(total_xlm, [
        {"label": "Freelancer A", "percent": 50, "account_exists": True},
        {"label": "Freelancer B", "percent": 30, "account_exists": True},
        {"label": "Freelancer C", "percent": 20, "account_exists": False},
    ])


if __name__ == "__main__":
    # Offline smoke build with throwaway keys. No network, no real funds.
    import json

    payer = Keypair.random()
    destinations = [Keypair.random().public_key for _ in range(3)]
    envelope = build_split_transaction(
        preset_plan(), destinations, payer.public_key, sequence=0)
    envelope.sign(payer)
    print(json.dumps(describe(envelope), indent=2))
