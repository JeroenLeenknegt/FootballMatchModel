"""Basistests voor de modelkern. Draaien: python -m pytest  (of: python tests/test_model.py)"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fmm import model as m  # noqa: E402


def test_score_matrix_is_distribution():
    mat = m.build_score_matrix(1.6, 1.1, rho=-0.13)
    assert abs(sum(map(sum, mat)) - 1) < 1e-9
    assert all(v >= 0 for row in mat for v in row)


def test_result_and_totals_probs_sum_to_one():
    mat = m.build_score_matrix(1.4, 1.2, rho=-0.12)
    ph, pd, pa = m._result_probs(mat)
    assert abs(ph + pd + pa - 1) < 1e-9
    over, under = m._ou(m._total_pmf(mat), 2.5)
    assert abs(over + under - 1) < 1e-9


def test_dixon_coles_raises_draw_probability():
    """Negatieve rho verschuift kans naar 0-0 en 1-1: meer gelijkspel dan onafhankelijke Poisson."""
    _, pd_dc, _ = m._result_probs(m.build_score_matrix(1.3, 1.1, rho=-0.13))
    _, pd_poisson, _ = m._result_probs(m.build_score_matrix(1.3, 1.1, rho=0.0))
    assert pd_dc > pd_poisson


def test_devig_removes_margin():
    fair = m._devig([1.90, 3.60, 4.20])
    assert abs(sum(fair) - 1) < 1e-12
    assert fair[0] > fair[1] > fair[2]


def test_home_advantage_and_strength():
    lh, la = m.calculate_xg(1.5, 1.2, 1.5, 1.2, 1.2, 1.5, league_code="eredivisie")
    assert lh > la                     # gelijke teams: thuisvoordeel geeft de thuisploeg meer goals
    lh2, _ = m.calculate_xg(1.5, 1.2, 2.0, 1.2, 1.2, 1.5, league_code="eredivisie")
    assert lh2 > lh                    # sterkere aanval → hogere lambda


def test_prior_blending_weights():
    """Zonder duels dit seizoen = prior; na K duels weegt dit seizoen 50%."""
    prior = {"scored_avg": 2.0, "conceded_avg": 1.0, "home_scored_avg": 2.2, "home_conceded_avg": 0.9,
             "away_scored_avg": 1.8, "away_conceded_avg": 1.1}
    leeg = {"scored_avg": 0, "conceded_avg": 0, "played_home": 0, "played_away": 0}
    assert m.blend_with_prior(leeg, prior, 1.5, 1.2)["scored_avg"] == 2.0
    acht = {"scored_avg": 1.0, "conceded_avg": 1.0, "played_home": 4, "played_away": 4}
    assert math.isclose(m.blend_with_prior(acht, prior, 1.5, 1.2)["scored_avg"], 1.5)


if __name__ == "__main__":
    for naam, f in list(globals().items()):
        if naam.startswith("test_"):
            f()
            print("ok ", naam)
