"""ETL Pipeline for Parliament Productivity Tracker."""

from pathlib import Path
from typing import Optional

import pandas as pd
from pydantic import BaseModel, field_validator


class SessionRecord(BaseModel):
    lok_sabha_number: int
    session_type: str
    actual_sitting_days: int
    total_hours_worked: float
    bills_passed: int

    @field_validator('actual_sitting_days')
    @classmethod
    def positive_days(cls, v):
        if v < 0:
            raise ValueError('sitting days must be non-negative')
        return v


class BillRecord(BaseModel):
    title: str
    bill_type: str
    ministry: str
    status: str
    lok_sabha_number: int


class ETLPipeline:
    """Extract, transform, and export analysis-ready datasets."""

    def __init__(self, db_manager):
        self.db = db_manager
        self.export_dir = Path('data/exports')
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export_session_summary(self) -> pd.DataFrame:
        """Export session-level summary with productivity metrics."""
        df = self.db.query_df("""
            SELECT
                s.*,
                ls.pm_name,
                ls.ruling_alliance,
                ROUND(s.actual_sitting_days * 100.0 / s.scheduled_days, 1) AS productivity_pct,
                ROUND(s.hours_lost_to_disruptions * 100.0 / NULLIF(s.total_hours_worked + s.hours_lost_to_disruptions, 0), 1) AS disruption_pct,
                ROUND(s.hours_lost_to_disruptions * 2.5 * 60 / 100.0, 2) AS disruption_cost_crores
            FROM sessions s
            JOIN lok_sabha_terms ls ON s.lok_sabha_number = ls.number
            ORDER BY s.lok_sabha_number, s.session_number
        """)
        df.to_csv(self.export_dir / 'session_summary.csv', index=False)
        return df

    def export_bill_analysis(self) -> pd.DataFrame:
        """Export bill-level data with classification."""
        df = self.db.query_df("""
            SELECT
                b.*,
                m.name AS sponsor_name,
                p.abbreviation AS sponsor_party,
                st.name AS sponsor_state
            FROM bills b
            LEFT JOIN members m ON b.introduced_by_id = m.id
            LEFT JOIN parties p ON m.party_id = p.id
            LEFT JOIN states st ON m.state_id = st.id
            ORDER BY b.lok_sabha_number, b.introduced_date
        """)
        df.to_csv(self.export_dir / 'bill_analysis.csv', index=False)
        return df

    def export_mp_scorecard(self) -> pd.DataFrame:
        """Export MP-level performance scorecard."""
        df = self.db.query_df("""
            SELECT
                m.id,
                m.name,
                m.constituency,
                m.lok_sabha_number,
                m.gender,
                m.age_at_election,
                m.education,
                m.is_first_term,
                p.abbreviation AS party,
                st.name AS state,
                st.region,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                COUNT(DISTINCT q.id) AS total_questions,
                SUM(CASE WHEN q.question_type = 'Starred' THEN 1 ELSE 0 END) AS starred_questions,
                SUM(CASE WHEN q.question_type = 'Unstarred' THEN 1 ELSE 0 END) AS unstarred_questions
            FROM members m
            JOIN parties p ON m.party_id = p.id
            JOIN states st ON m.state_id = st.id
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY m.id
            ORDER BY m.lok_sabha_number, total_questions DESC
        """)
        df.to_csv(self.export_dir / 'mp_scorecard.csv', index=False)
        return df

    def export_disruption_report(self) -> pd.DataFrame:
        """Export disruption analysis data."""
        df = self.db.query_df("""
            SELECT
                d.*,
                s.lok_sabha_number,
                s.session_type,
                p.abbreviation AS initiating_party,
                ROUND(d.duration_minutes * 2.5 / 100.0, 4) AS cost_crores
            FROM disruptions d
            JOIN sessions s ON d.session_id = s.id
            LEFT JOIN parties p ON d.initiated_by_party_id = p.id
            ORDER BY s.lok_sabha_number, d.date
        """)
        df.to_csv(self.export_dir / 'disruption_report.csv', index=False)
        return df

    def export_all(self) -> dict:
        """Run all exports. Returns dict of DataFrames."""
        exports = {
            'session_summary': self.export_session_summary(),
            'bill_analysis': self.export_bill_analysis(),
            'mp_scorecard': self.export_mp_scorecard(),
            'disruption_report': self.export_disruption_report(),
        }
        print(f'Exported {len(exports)} datasets to {self.export_dir}/')
        for name, df in exports.items():
            print(f'  {name}: {len(df):,} rows')
        return exports
