"""Tests for Parliament database layer."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.database.db_manager import DatabaseManager


@pytest.fixture(scope='module')
def db(tmp_path_factory):
    path = tmp_path_factory.mktemp('data') / 'test.db'
    manager = DatabaseManager(str(path))
    manager.init_schema()
    return manager


class TestSchema:
    def test_tables_created(self, db):
        expected = {'parties', 'states', 'lok_sabha_terms', 'sessions',
                    'members', 'bills', 'questions', 'disruptions', 'attendance'}
        for table in expected:
            assert db.table_exists(table), f'{table} not created'

    def test_foreign_keys_enabled(self, db):
        with db.get_connection() as conn:
            result = conn.execute('PRAGMA foreign_keys').fetchone()
            assert result[0] == 1


class TestCRUD:
    def test_insert_and_query(self, db):
        db.execute(
            'INSERT OR IGNORE INTO parties (name, abbreviation, alliance) VALUES (?, ?, ?)',
            ('Test Party', 'TP', 'Others')
        )
        df = db.query_df("SELECT * FROM parties WHERE abbreviation = 'TP'")
        assert len(df) == 1
        assert df.iloc[0]['name'] == 'Test Party'

    def test_get_row_count(self, db):
        count = db.get_row_count('parties')
        assert count >= 1

    def test_invalid_table_rejected(self, db):
        with pytest.raises(ValueError, match='Invalid table'):
            db.get_row_count('nonexistent')

    def test_get_all_counts(self, db):
        counts = db.get_all_counts()
        assert 'parties' in counts
        assert isinstance(counts['parties'], int)


class TestReset:
    def test_reset_database(self, db):
        db.reset_database()
        assert db.table_exists('parties')
        assert db.get_row_count('parties') == 0
