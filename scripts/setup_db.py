#!/usr/bin/env python3
"""Setup script: Initialize database and compile parliamentary data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.db_manager import DatabaseManager
from src.collection.data_compiler import ParliamentDataCompiler
from src.pipeline.etl import ETLPipeline


def main():
    print('=' * 60)
    print('Parliament Productivity Tracker - Database Setup')
    print('=' * 60)

    db = DatabaseManager('data/parliament.db')

    print('\n--- Phase 1: Schema Initialization (clean rebuild) ---')
    db.reset_database()
    print('Schema initialized (previous data cleared).\n')

    print('--- Phase 2: Data Compilation ---')
    compiler = ParliamentDataCompiler(db)
    counts = compiler.compile_all()

    print('\n--- Phase 3: ETL Export ---')
    etl = ETLPipeline(db)
    etl.export_all()

    print('\n--- Summary ---')
    total = sum(counts.values())
    print(f'Total records in database: {total:,}')
    print('Database: data/parliament.db')
    print('Exports:  data/exports/*.csv')
    print('=' * 60)


if __name__ == '__main__':
    main()
