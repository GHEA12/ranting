"""Submit the Ranting preset split to Stellar testnet. Owner step.

This is the only file that touches the network. It refuses to run without
the explicit --i-approve-submit flag, so building, testing, and reading the
code never send anything anywhere.

What it does, in order:
1. Loads the payer and recipient keys from a local JSON file (mode 600,
   never committed, never printed).
2. Reads the payer account from Horizon testnet for a fresh sequence.
3. Checks which recipients already exist on the ledger. A recipient with
   no account joins through create_account in the same transaction.
4. Plans the 100 XLM 50/30/20 split with split.py, builds one atomic
   transaction with build_tx.py, signs it, and submits it to Horizon.
5. Writes proof.json with the transaction hash, ledger, explorer link,
   and the balance of every recipient after the split.

Testnet only. The XLM here is not real money.
"""
import argparse
import json
import os
import sys

from stellar_sdk import Keypair, Server
from stellar_sdk.exceptions import NotFoundError

from build_tx import build_split_transaction, describe
from split import plan_split

HORIZON = "https://horizon-testnet.stellar.org"
LABELS = ["Freelancer A", "Freelancer B", "Freelancer C"]
PERCENTS = [50, 30, 20]
TOTAL_XLM = "100"


def balance(server, public_key):
    account = server.accounts().account_id(public_key).call()
    return next(b["balance"] for b in account["balances"]
                if b["asset_type"] == "native")


def account_exists(server, public_key):
    try:
        server.accounts().account_id(public_key).call()
        return True
    except NotFoundError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keys", required=True,
                        help="path to the local keys JSON, mode 600")
    parser.add_argument("--out", default="proof.json")
    parser.add_argument("--i-approve-submit", action="store_true",
                        help="required: confirms the owner approves "
                             "submitting to Horizon testnet")
    args = parser.parse_args()

    if not args.i_approve_submit:
        print("Refusing to submit. Re-run with --i-approve-submit once "
              "the owner has approved the Horizon testnet submit.")
        return 2

    with open(args.keys) as f:
        keys = json.load(f)
    payer = Keypair.from_secret(keys["payer_secret"])
    recipients = [Keypair.from_secret(s) for s in keys["recipient_secrets"]]

    server = Server(HORIZON)
    exists = [account_exists(server, kp.public_key) for kp in recipients]
    plan = plan_split(TOTAL_XLM, [
        {"label": label, "percent": percent, "account_exists": found}
        for label, percent, found in zip(LABELS, PERCENTS, exists)
    ])

    account = server.load_account(payer.public_key)
    envelope = build_split_transaction(
        plan, [kp.public_key for kp in recipients],
        payer.public_key, sequence=account.sequence)
    envelope.sign(payer)
    summary = describe(envelope)
    print("Submitting one atomic transaction:", json.dumps(summary, indent=2))

    response = server.submit_transaction(envelope)
    proof = {
        **summary,
        "submitted": True,
        "successful": response["successful"],
        "ledger": response["ledger"],
        "tx_hash": response["hash"],
        "explorer": ("https://stellar.expert/explorer/testnet/tx/"
                     + response["hash"]),
        "horizon_tx": f"{HORIZON}/transactions/{response['hash']}",
        "payer_balance_after_xlm": balance(server, payer.public_key),
        "recipients": [
            {"label": label, "public_key": kp.public_key,
             "percent": percent, "account_existed_before": found,
             "balance_after_xlm": balance(server, kp.public_key)}
            for label, percent, found, kp
            in zip(LABELS, PERCENTS, exists, recipients)
        ],
    }
    fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    with os.fdopen(fd, "w") as f:
        json.dump(proof, f, indent=2)
    print(json.dumps(proof, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
