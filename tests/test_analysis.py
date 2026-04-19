"""Tests for analysis modules."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.database.db_manager import DatabaseManager
from src.collection.data_compiler import ParliamentDataCompiler
from src.analysis.session_analysis import SessionAnalysis
from src.analysis.bill_analysis import BillAnalysis
from src.analysis.mp_analysis import MPAnalysis
from src.analysis.party_analysis import PartyAnalysis


@pytest.fixture(scope='module')
def db(tmp_path_factory):
    """Set up a small test database with compiled data."""
    path = tmp_path_factory.mktemp('data') / 'test_analysis.db'
    manager = DatabaseManager(str(path))
    compiler = ParliamentDataCompiler(manager)
    compiler.compile_all()
    return manager


class TestSessionAnalysis:
    def test_productivity_trend(self, db):
        sa = SessionAnalysis(db)
        df = sa.get_productivity_trend()
        assert len(df) == 4  # 4 Lok Sabha terms
        assert 'productivity_pct' in df.columns
        assert all(df['productivity_pct'] > 0)

    def test_session_type_comparison(self, db):
        sa = SessionAnalysis(db)
        df = sa.get_session_type_comparison()
        assert len(df) == 3  # Budget, Monsoon, Winter
        assert set(df['session_type']) == {'Budget', 'Monsoon', 'Winter'}

    def test_productivity_index(self, db):
        sa = SessionAnalysis(db)
        df = sa.compute_productivity_index()
        assert len(df) == 4
        assert all(0 <= v <= 1 for v in df['productivity_index'])

    def test_disruption_cost(self, db):
        sa = SessionAnalysis(db)
        df = sa.compute_disruption_cost()
        assert all(df['cost_crores'] >= 0)

    def test_decline_test(self, db):
        sa = SessionAnalysis(db)
        result = sa.test_productivity_decline()
        assert 'correlation' in result
        assert 'p_value' in result
        assert result['trend'] in ('declining', 'improving')

    def test_bills_per_day(self, db):
        sa = SessionAnalysis(db)
        df = sa.bills_per_sitting_day()
        assert all(df['bills_per_day'] > 0)


class TestBillAnalysis:
    def test_bill_status(self, db):
        ba = BillAnalysis(db)
        df = ba.get_bill_status_summary()
        assert len(df) == 4
        assert all(df['passage_rate'] > 0)

    def test_bill_types(self, db):
        ba = BillAnalysis(db)
        df = ba.get_bill_type_breakdown()
        assert len(df) >= 3

    def test_ministry_workload(self, db):
        ba = BillAnalysis(db)
        df = ba.get_ministry_workload()
        assert len(df) > 0

    def test_committee_referral(self, db):
        ba = BillAnalysis(db)
        df = ba.get_committee_referral_rate()
        assert len(df) == 4

    def test_debate_decline_test(self, db):
        ba = BillAnalysis(db)
        result = ba.test_debate_time_decline()
        assert 'p_value' in result

    def test_money_vs_ordinary(self, db):
        ba = BillAnalysis(db)
        result = ba.money_bill_vs_ordinary()
        assert 'money_bill_passage_rate' in result or 'error' in result


class TestMPAnalysis:
    def test_attendance_by_party(self, db):
        mp = MPAnalysis(db)
        df = mp.get_attendance_by_party(17)
        assert len(df) > 0
        assert 'avg_attendance' in df.columns

    def test_gender_analysis(self, db):
        mp = MPAnalysis(db)
        df = mp.get_gender_analysis()
        assert len(df) > 0

    def test_top_performers(self, db):
        mp = MPAnalysis(db)
        df = mp.get_top_performers(17, 10)
        assert len(df) == 10

    def test_state_participation(self, db):
        mp = MPAnalysis(db)
        df = mp.get_state_wise_participation(17)
        assert len(df) > 0

    def test_gender_gap_test(self, db):
        mp = MPAnalysis(db)
        result = mp.test_gender_attendance_gap(17)
        assert 'p_value' in result or 'error' in result

    def test_age_distribution(self, db):
        mp = MPAnalysis(db)
        df = mp.get_age_distribution(17)
        assert len(df) > 0

    def test_first_term_analysis(self, db):
        mp = MPAnalysis(db)
        df = mp.get_first_term_analysis()
        assert len(df) > 0


class TestPartyAnalysis:
    def test_party_overview(self, db):
        pa = PartyAnalysis(db)
        df = pa.get_party_overview(17)
        assert len(df) > 0
        assert 'seats' in df.columns

    def test_disruption_by_party(self, db):
        pa = PartyAnalysis(db)
        df = pa.get_disruption_by_party(17)
        assert len(df) > 0

    def test_alliance_comparison(self, db):
        pa = PartyAnalysis(db)
        df = pa.get_alliance_comparison()
        assert len(df) > 0

    def test_ruling_vs_opposition(self, db):
        pa = PartyAnalysis(db)
        result = pa.ruling_vs_opposition_attendance(17)
        assert 'ruling_alliance' in result or 'error' in result
