"""Party-level parliamentary analytics."""

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


class PartyAnalysis:
    """Analyzes party-wise parliamentary performance and behavior."""

    def __init__(self, db_manager):
        self.db = db_manager

    def get_party_overview(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Comprehensive party performance scorecard."""
        return self.db.query_df("""
            SELECT
                p.abbreviation AS party,
                p.alliance,
                COUNT(DISTINCT m.id) AS seats,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                COUNT(DISTINCT q.id) AS total_questions,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM parties p
            JOIN members m ON m.party_id = p.id AND m.lok_sabha_number = ?
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY p.id
            HAVING COUNT(DISTINCT m.id) >= 2
            ORDER BY seats DESC
        """, (lok_sabha,))

    def get_disruption_by_party(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Which parties cause the most disruptions? (Lok Sabha only)"""
        return self.db.query_df("""
            SELECT
                p.abbreviation AS party,
                COUNT(*) AS disruption_count,
                SUM(d.duration_minutes) AS total_minutes,
                ROUND(SUM(d.duration_minutes) / 60.0, 1) AS total_hours,
                ROUND(SUM(d.duration_minutes) * 2.5 / 100.0, 2) AS cost_crores
            FROM disruptions d
            JOIN parties p ON d.initiated_by_party_id = p.id
            JOIN sessions s ON d.session_id = s.id
            WHERE s.lok_sabha_number = ? AND d.house IN ('Lok Sabha', 'Both')
            GROUP BY p.id
            ORDER BY total_minutes DESC
        """, (lok_sabha,))

    def get_disruption_reasons(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Most common reasons for disruptions (Lok Sabha only)."""
        return self.db.query_df("""
            SELECT
                d.reason,
                COUNT(*) AS frequency,
                SUM(d.duration_minutes) AS total_minutes,
                ROUND(AVG(d.duration_minutes), 1) AS avg_duration_minutes
            FROM disruptions d
            JOIN sessions s ON d.session_id = s.id
            WHERE s.lok_sabha_number = ? AND d.house IN ('Lok Sabha', 'Both')
            GROUP BY d.reason
            ORDER BY total_minutes DESC
        """, (lok_sabha,))

    def get_alliance_comparison(self) -> pd.DataFrame:
        """NDA vs UPA vs Others performance comparison across terms."""
        return self.db.query_df("""
            SELECT
                m.lok_sabha_number,
                p.alliance,
                COUNT(DISTINCT m.id) AS mp_count,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM members m
            JOIN parties p ON m.party_id = p.id
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY m.lok_sabha_number, p.alliance
            ORDER BY m.lok_sabha_number, p.alliance
        """)

    def get_question_type_by_party(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Question type distribution by party."""
        return self.db.query_df("""
            SELECT
                p.abbreviation AS party,
                q.question_type,
                COUNT(*) AS count,
                SUM(q.was_answered) AS answered,
                ROUND(SUM(q.was_answered) * 100.0 / COUNT(*), 1) AS answer_rate
            FROM questions q
            JOIN members m ON q.member_id = m.id
            JOIN parties p ON m.party_id = p.id
            JOIN sessions s ON q.session_id = s.id
            WHERE s.lok_sabha_number = ?
            GROUP BY p.id, q.question_type
            HAVING COUNT(*) >= 10
            ORDER BY p.abbreviation, q.question_type
        """, (lok_sabha,))

    def ruling_vs_opposition_attendance(self, lok_sabha: int = 17) -> dict:
        """Statistical comparison of ruling vs opposition attendance."""
        ls_alliance = {14: 'UPA', 15: 'UPA', 16: 'NDA', 17: 'NDA'}
        ruling = ls_alliance.get(lok_sabha, 'NDA')

        df = self.db.query_df("""
            SELECT p.alliance, AVG(a.attendance_pct) AS avg_att
            FROM members m
            JOIN parties p ON m.party_id = p.id
            JOIN attendance a ON a.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY m.id, p.alliance
        """, (lok_sabha,))

        ruling_att = df[df['alliance'] == ruling]['avg_att']
        opp_att = df[df['alliance'] != ruling]['avg_att']

        if len(ruling_att) < 5 or len(opp_att) < 5:
            return {'error': 'insufficient data'}

        t_stat, p_value = stats.ttest_ind(ruling_att, opp_att)
        return {
            'ruling_alliance': ruling,
            'ruling_mean_attendance': round(float(ruling_att.mean()), 1),
            'opposition_mean_attendance': round(float(opp_att.mean()), 1),
            't_statistic': round(float(t_stat), 3),
            'p_value': round(float(p_value), 4),
            'significant': p_value < 0.05,
        }
