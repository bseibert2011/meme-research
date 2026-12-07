from collector.swaps import parse_swap, fee_payer, WSOL

W = "WALLET111"
OTHER = "POOLVAULT"


def tx(pre_lamports, post_lamports, pre_tok, post_tok, err=None, fee=5000):
    """pre_tok/post_tok: list of (owner, mint, uiAmount)."""
    def bal(lst):
        return [{"accountIndex": i, "mint": m, "owner": o,
                 "uiTokenAmount": {"uiAmount": a, "amount": str(int(a * 1e6)), "decimals": 6}}
                for i, (o, m, a) in enumerate(lst)]
    return {
        "blockTime": 1796644800,
        "slot": 1,
        "transaction": {"signatures": ["SIG1"],
                        "message": {"accountKeys": [{"pubkey": W, "signer": True}, {"pubkey": OTHER, "signer": False}]}},
        "meta": {"err": err, "fee": fee, "preBalances": [pre_lamports, 0], "postBalances": [post_lamports, 0],
                 "preTokenBalances": bal(pre_tok), "postTokenBalances": bal(post_tok)},
    }


def test_buy_sol_for_token():
    t = tx(2_000_000_000, 1_000_000_000, [(OTHER, "MEME", 1e6)], [(OTHER, "MEME", 0.5e6), (W, "MEME", 0.5e6)])
    s = parse_swap(t, W)
    assert s["side"] == "buy" and s["mint"] == "MEME"
    assert s["sol"] == 1.0 and s["tokens"] == 500000.0
    assert s["sig"] == "SIG1" and s["ts"] == "2026-12-07T12:00:00+00:00"


def test_sell_token_for_sol():
    t = tx(1_000_000_000, 3_000_000_000, [(W, "MEME", 100.0)], [(W, "MEME", 0.0)])
    s = parse_swap(t, W)
    assert s["side"] == "sell" and s["sol"] == 2.0 and s["tokens"] == 100.0


def test_wsol_counts_as_sol():
    t = tx(1_000_000_000, 1_000_000_000, [(W, WSOL, 3.0)], [(W, WSOL, 1.0), (W, "MEME", 50.0)])
    s = parse_swap(t, W)
    assert s["side"] == "buy" and s["sol"] == 2.0 and s["tokens"] == 50.0


def test_failed_tx_ignored():
    t = tx(2_000_000_000, 1_000_000_000, [], [(W, "MEME", 5.0)], err={"InstructionError": [0, "x"]})
    assert parse_swap(t, W) is None


def test_plain_transfer_ignored():
    # received tokens without paying SOL (airdrop/transfer)
    t = tx(1_000_000_000, 999_995_000, [], [(W, "MEME", 5.0)])
    assert parse_swap(t, W) is None


def test_two_tokens_changed_ignored():
    t = tx(2_000_000_000, 1_000_000_000, [(W, "A", 10.0)], [(W, "A", 0.0), (W, "B", 5.0)])
    assert parse_swap(t, W) is None


def test_fee_payer():
    assert fee_payer(tx(1, 1, [], [])) == W
    assert fee_payer(None) is None
