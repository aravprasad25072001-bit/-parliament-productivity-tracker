"""Tests for data compilation pipeline."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.database.db_manager import DatabaseManager
from src.collection.data_compiler import ParliamentDataCompiler
from src.pipeline.etl import ETLPipeline


@pytest.fixture(scope='module')
def compiled_db(tmp_path_factory):
    path = tmp_path_factory.mktemp('data') / 'test_pipeline.db'
    manager = DatabaseManager(str(path))
    compiler = ParliamentDataCompiler(manager)
    counts = compiler.compile_all()
    return manager, counts


class TestDataCompiler:
    def test_all_tables_populated(self, compiled_db):
        db, counts = compiled_db
        for table in ['parties', 'states', 'lok_sabha_terms', 'sessions',
                      'members', 'bills', 'questions', 'disruptions', 'attendance']:
            assert counts[table] > 0, f'{table} is empty'

    def test_party_count(self, compiled_db):
        _, counts = compiled_db
        assert counts['parties'] == 20

    def test_state_count(self, compiled_db):
        _, counts = compiled_db
        assert counts['states'] == 36

    def test_session_count(self, compiled_db):
        _, counts = compiled_db
        assert counts['sessions'] == 59

    def test_member_count(self, compiled_db):
        _, counts = compiled_db
        assert counts['members'] > 2000

    def test_questions_volume(self, compiled_db):
        _, counts = compiled_db
        assert counts['questions'] > 100000

    def test_lok_sabha_terms(self, compiled_db):
        db, _ = compiled_db
        df = db.query_df('SELECT * FROM lok_sabha_terms ORDER BY number')
        assert len(df) == 4
        assert list(df['number']) == [14, 15, 16, 17]


class TestETL:
    def test_session_export(self, compiled_db, tmp_path):
        db, _ = compiled_db
        etl = ETLPipeline(db)
        etl.export_dir = tmp_path
        df = etl.export_session_summary()
        assert len(df) == 59
        assert 'productivity_pct' in df.columns
        assert (tmp_path / 'session_summary.csv').exists()

    def test_bill_export(self, compiled_db, tmp_path):
        db, _ = compiled_db
        etl = ETLPipeline(db)
        etl.export_dir = tmp_path
        df = etl.export_bill_analysis()
        assert len(df) > 0
        assert (tmp_path / 'bill_analysis.csv').exists()

    def test_mp_scorecard_export(self, compiled_db, tmp_path):
        db, _ = compiled_db
        etl = ETLPipeline(db)
        etl.export_dir = tmp_path
        df = etl.export_mp_scorecard()
        assert len(df) > 2000
        assert 'party' in df.columns
        assert (tmp_path / 'mp_scorecard.csv').exists()

    def test_disruption_export(self, compiled_db, tmp_path):
        db, _ = compiled_db
        etl = ETLPipeline(db)
        etl.export_dir = tmp_path
        df = etl.export_disruption_report()
        assert len(df) > 0
        assert 'cost_crores' in df.columns
