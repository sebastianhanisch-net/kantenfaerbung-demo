"""kfb_rng.py ist eine Kopie von rundreise-planung/gemeinsam/rr_rng.py (Festlegung M1): eingefrorene Ausgaben und, falls die Quelle da ist, Gleichheit."""

from pathlib import Path

import kfb_rng as R

QUELLE = Path(__file__).resolve().parents[2] / "rundreise-planung" / "gemeinsam" / "rr_rng.py"


def test_splitmix64_bekannte_folge_zum_zufalls_seed_null():
    r = R.SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_random_anker_bitgleich():
    r = R.SplitMix64(42)
    assert [r.random().hex() for _ in range(2)] == ["0x1.7bae644c5fd6dp-1", "0x1.477f199d93378p-3"]


def test_normal_und_expovariate_anker():
    r = R.SplitMix64(42)
    assert [r.normal() for _ in range(3)] == [0.4147197504315306, -0.8918862136277563, 1.7295930879374024]
    r = R.SplitMix64(7)
    assert [r.expovariate(2.0) for _ in range(3)] == [0.9880345195166049, 0.033861630634414074, 4.620441956746282]


def test_below_und_shuffle():
    r = R.SplitMix64(1)
    assert all(0 <= r.below(7) < 7 for _ in range(200))
    items = list(range(10))
    r.shuffle(items)
    assert sorted(items) == list(range(10)) and items != list(range(10))


def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden():
    if not QUELLE.is_file():
        return  # in der CI liegt nur dieser Ordner vor; dort zählen die eingefrorenen Werte oben
    assert (Path(R.__file__).read_bytes().replace(b"\r\n", b"\n")) == QUELLE.read_bytes().replace(b"\r\n", b"\n")
