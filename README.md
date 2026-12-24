# Ranting

**One payroll payment, branching atomically to the whole team on Stellar.**

A small team lead pays three freelancers 100 XLM. Ranting branches that one
payment inside a single Stellar transaction, so everyone is paid in full or
no one is paid at all. A freelancer who has no Stellar account yet still
gets in: their account is created by a `create_account` operation in the
same transaction, with their share as the starting balance. No follow up
transfers, no half paid team.


## 4 clicks for judges

1. Open `index.html`. The preset is already there: 100 XLM to three
   freelancers, 50, 30, and 20 percent. No wallet, no keys, no funds.
2. Change the total and the percentages. Every share recalculates in
   stroops on the spot, and the branches move with the numbers.
3. Try to break it. Percentages that do not total 100 are refused, and a
   new account share under the 1 XLM `create_account` minimum is flagged.
4. Read the Proof section on the page, then open the explorer link.
   The 100 XLM split is on Stellar testnet, ledger 6410771.

## Proof, as it stands

| When | What | State |
| --- | --- | --- |
| 18 Dec 2026 | Testnet spike: payer and two recipients funded by Friendbot, the 100 XLM split transaction built and signed, including `create_account` for the new recipient | Signed, not submitted |
| 23 Dec 2026 | Split planner with stroop exact largest remainder math, dry run page | Tested |
| 24 Dec 2026 | Planner wired to a real transaction build. The preset was built and signed offline, then decoded back from its XDR and checked branch by branch: `payment` 50 XLM, `payment` 30 XLM, `create_account` 20 XLM, fee 3000 stroops, memo `Ranting payroll split` | Prepared hash `c6d11c6969ee23d550f09f579b32835a6b7f2b0655126da32054dc888024a580` |
| 24 Dec 2026 | Submitted to Horizon testnet with owner approval. One atomic transaction, ledger 6410771, fee 300 stroops, Freelancer C account created with 20 XLM | On ledger: [`9afcc3078c266be4f58863ee52b20a5afaa5a10470d541860a97ebbca8e34cbb`](https://stellar.expert/explorer/testnet/tx/9afcc3078c266be4f58863ee52b20a5afaa5a10470d541860a97ebbca8e34cbb) |

7 of 7 tests pass: the 50/30/20 preset, no stroop lost on an awkward
total, percentages must total 100, a new account under 1 XLM is rejected,
and the built transaction decodes back with every branch intact.

## How Stellar is used

The Stellar primitive is the product, not decoration. Remove it and there
is no Ranting.

| Stellar feature | What it does here |
| --- | --- |
| Multi operation transaction | Two `payment` operations and one `create_account` operation settle as one atomic unit. Everyone, or no one |
| `create_account` | A recipient without an account joins the same payroll transaction, share as starting balance |
| Stroop precision | Shares are counted in stroops with the largest remainder method, exact to the last stroop |
| Horizon testnet | Account reads, recipient existence checks, and the submit step in `submit_testnet.py` |
| Friendbot | Testnet funding for the spike accounts, no real money anywhere |

## Run it yourself

```bash
pip install -r requirements.txt
python -m pytest -q          # 7 tests, offline
python build_tx.py           # offline smoke build with throwaway keys
```

Open `index.html` in any browser for the dry run. It is a single static
file with no build step, ready to deploy as is. `vercel.json` is included
for a static deploy on Vercel.

## The submit step, owner only

`submit_testnet.py` is the only file that touches the network, and it
refuses to run without an explicit approval flag:

```bash
python submit_testnet.py --keys /path/to/keys.json --i-approve-submit
```

It reads the payer account from Horizon testnet for a fresh sequence,
checks which recipients already exist on the ledger, plans the split,
builds and signs one atomic transaction, submits it, and writes
`proof.json` with the transaction hash, ledger, explorer link, and every
recipient balance after the split. Because the sequence is read fresh, the
final ledger hash differs from the prepared hash above, as expected. Keys stay in a
local mode 600 file, never committed, never printed.

## The honest limits

This is testnet. The XLM in this demo is not real money and cannot be
cashed out. One 100 XLM preset split is proven on the testnet ledger;
scheduling, mainnet, and a wallet flow for team leads are not built yet. A recipient without an
account must receive at least 1 XLM, a Stellar `create_account` rule.
