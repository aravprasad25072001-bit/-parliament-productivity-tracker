"""MP performance and participation analysis."""

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


class MPAnalysis:
    """Analyzes Member of Parliament participation and performance."""

    def __init__(self, db_manager):
        self.db = db_manager

    def get_attendance_by_party(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Average attendance by party for a given Lok Sabha term."""
        return self.db.query_df("""
            SELECT
                p.abbreviation AS party,
                COUNT(DISTINCT m.id) AS mp_count,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(MIN(a.attendance_pct), 1) AS min_attendance,
                ROUND(MAX(a.attendance_pct), 1) AS max_attendance
            FROM members m
            JOIN parties p ON m.party_id = p.id
            JOIN attendance a ON a.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY p.id
            HAVING COUNT(DISTINCT m.id) >= 3
            ORDER BY avg_attendance DESC
        """, (lok_sabha,))

    def get_gender_analysis(self) -> pd.DataFrame:
        """Gender representation and participation trends."""
        return self.db.query_df("""
            SELECT
                m.lok_sabha_number,
                m.gender,
                COUNT(DISTINCT m.id) AS mp_count,
                ROUND(COUNT(DISTINCT m.id) * 100.0 /
                    SUM(COUNT(DISTINCT m.id)) OVER (PARTITION BY m.lok_sabha_number), 1) AS pct,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM members m
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY m.lok_sabha_number, m.gender
            ORDER BY m.lok_sabha_number, m.gender
        """)

    def get_first_term_analysis(self) -> pd.DataFrame:
        """Compare first-term vs experienced MPs on key metrics."""
        return self.db.query_df("""
            SELECT
                m.lok_sabha_number,
                CASE WHEN m.is_first_term = 1 THEN 'First Term' ELSE 'Experienced' END AS experience,
                COUNT(DISTINCT m.id) AS mp_count,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM members m
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY m.lok_sabha_number, m.is_first_term
            ORDER BY m.lok_sabha_number
        """)

    def get_top_performers(self, lok_sabha: int = 17, limit: int = 20) -> pd.DataFrame:
        """Top performing MPs by composite score."""
        return self.db.query_df("""
            SELECT
                m.name,
                p.abbreviation AS party,
                st.name AS state,
                m.gender,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                COUNT(DISTINCT q.id) AS total_questions,
                ROUND(AVG(a.attendance_pct) * 0.4 + COUNT(DISTINCT q.id) * 0.01 * 0.6, 2) AS composite_score
            FROM members m
            JOIN parties p ON m.party_id = p.id
            JOIN states st ON m.state_id = st.id
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY m.id
            ORDER BY composite_score DESC
            LIMIT ?
        """, (lok_sabha, limit))

    def get_state_wise_participation(self, lok_sabha: int = 17) -> pd.DataFrame:
        """State-wise MP participation metrics."""
        return self.db.query_df("""
            SELECT
                st.name AS state,
                st.region,
                st.lok_sabha_seats AS total_seats,
                COUNT(DISTINCT m.id) AS active_mps,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM states st
            LEFT JOIN members m ON m.state_id = st.id AND m.lok_sabha_number = ?
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            GROUP BY st.id
            HAVING COUNT(DISTINCT m.id) > 0
            ORDER BY avg_attendance DESC
        """, (lok_sabha,))

    def get_age_distribution(self, lok_sabha: int = 17) -> pd.DataFrame:
        """Age distribution of MPs and its correlation with activity."""
        return self.db.query_df("""
            SELECT
                CASE
                    WHEN age_at_election < 35 THEN 'Under 35'
                    WHEN age_at_election < 45 THEN '35-44'
                    WHEN age_at_election < 55 THEN '45-54'
                    WHEN age_at_election < 65 THEN '55-64'
                    ELSE '65+'
                END AS age_group,
                COUNT(*) AS mp_count,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / COUNT(DISTINCT m.id), 1) AS questions_per_mp
            FROM members m
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY age_group
            ORDER BY
                CASE age_group
                    WHEN 'Under 35' THEN 1
                    WHEN '35-44' THEN 2
                    WHEN '45-54' THEN 3
                    WHEN '55-64' THEN 4
                    WHEN '65+' THEN 5
                END
        """, (lok_sabha,))

    def test_gender_attendance_gap(self, lok_sabha: int = 17) -> dict:
        """Statistical test for gender-based attendance difference."""
        df = self.db.query_df("""
            SELECT m.gender, AVG(a.attendance_pct) AS avg_att
            FROM members m
            JOIN attendance a ON a.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY m.id, m.gender
        """, (lok_sabha,))

        male = df[df['gender'] == 'Male']['avg_att']
        female = df[df['gender'] == 'Female']['avg_att']

        if len(male) < 5 or len(female) < 5:
            return {'error': 'insufficient data'}

        t_stat, p_value = stats.ttest_ind(male, female)
        return {
            'male_mean_attendance': round(float(male.mean()), 1),
            'female_mean_attendance': round(float(female.mean()), 1),
            't_statistic': round(float(t_stat), 3),
            'p_value': round(float(p_value), 4),
            'significant': p_value < 0.05,
        }

    def get_education_analysis(self, lok_sabha: int = 17) -> pd.DataFrame:
        """MP performance by education level."""
        return self.db.query_df("""
            SELECT
                m.education,
                COUNT(DISTINCT m.id) AS mp_count,
                ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
                ROUND(COUNT(DISTINCT q.id) * 1.0 / NULLIF(COUNT(DISTINCT m.id), 0), 1) AS questions_per_mp
            FROM members m
            LEFT JOIN attendance a ON a.member_id = m.id
            LEFT JOIN questions q ON q.member_id = m.id
            WHERE m.lok_sabha_number = ?
            GROUP BY m.education
            HAVING COUNT(DISTINCT m.id) >= 5
            ORDER BY avg_attendance DESC
        """, (lok_sabha,))
