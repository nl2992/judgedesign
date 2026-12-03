import sys, pathlib, json, numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign import backends_jb as B

U = dict(pair_id="p", source="s", question="Q?", resp0="RESP_DATASET_A", resp1="RESP_DATASET_B", swap0=0)


def test_parse_pick_strict():
    assert B.parse_pick(" A\n") == "A" and B.parse_pick("B") == "B"
    assert B.parse_pick("A.") is None and B.parse_pick("") is None and B.parse_pick("The answer is A") is None and B.parse_pick(None) is None


def test_orientation_and_mapping_roundtrip():
    for swap0 in (0, 1):
        for o in (0, 1):
            u = dict(U, swap0=swap0)
            msgs, swapped = B.build_messages(u, 0, o)
            txt = msgs[0]["content"]
            first = "RESP_DATASET_B" if swapped else "RESP_DATASET_A"
            assert txt.index("[Response A]") < txt.index(first) < txt.index("[Response B]")
            be = B.PanelBackend([u], [lambda m, n: "A"] * 3)
            # shown 'A' is dataset 0 unless swapped
            assert be.call(0, 0, 2 * 0 + o, 0) == int(swapped)


def test_order_swap_flips_dataset_pick_for_a_fixed_reply():
    be = B.PanelBackend([U], [lambda m, n: "A"] * 3)
    assert be.call(0, 0, 0, 0) != be.call(0, 0, 1, 0)       # same reply 'A', opposite order -> opposite dataset label


def test_live_gate_blocks_without_env(monkeypatch):
    monkeypatch.delenv("JD_ALLOW_LIVE", raising=False)
    for ch in (B.codex_chat(), B.deepseek_chat(), B.local_chat()):
        with pytest.raises(RuntimeError, match="JD_ALLOW_LIVE"):
            ch([{"role": "user", "content": "x"}], 0)


def test_rubrics_differ_and_fill():
    t1 = B.build_messages(U, 0, 0)[0][0]["content"]; t2 = B.build_messages(U, 1, 0)[0][0]["content"]
    assert t1 != t2 and "Q?" in t1 and "Ignore style" in t2 and "{" not in t1 + t2


def test_real_data_loader_counts():
    paths = [ROOT / "data/raw/judgebench/gpt.jsonl", ROOT / "data/raw/judgebench/claude.jsonl"]
    if not all(p.exists() for p in paths):
        pytest.skip("raw data not present")
    units, y = B.load_units(paths)
    assert len(units) == 527 and set(np.unique(y)) <= {0, 1} and 0.4 < y.mean() < 0.6


def test_deepseek_failures_are_classified(monkeypatch):
    import urllib.error, http.client
    from judgedesign import backends_jb as B
    from judgedesign.runner_jb import TransportError
    monkeypatch.setenv("JD_ALLOW_LIVE", "1"); monkeypatch.setenv("DEEPSEEK_API_KEY", "x")
    chat = B.deepseek_chat()
    def boom(exc):
        def f(*a, **k): raise exc
        return f
    for exc, kind in ((ConnectionResetError(), TransportError), (TimeoutError(), TransportError), (http.client.IncompleteRead(b""), TransportError),
                      (urllib.error.HTTPError("u", 429, "m", {}, None), TransportError), (urllib.error.HTTPError("u", 503, "m", {}, None), TransportError),
                      (urllib.error.HTTPError("u", 401, "m", {}, None), RuntimeError)):
        monkeypatch.setattr(B.urllib.request, "urlopen", boom(exc))
        with pytest.raises(kind) as ei:
            chat([{"role": "user", "content": "q"}], 0)
        assert (type(ei.value) is TransportError) == (kind is TransportError)
