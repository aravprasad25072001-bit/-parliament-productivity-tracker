"""Bill lifecycle and legislative analysis."""

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


class BillAnalysis:
    """Analyzes bill passage patterns, types, and legislative efficiency."""

    def __init__(self, db_manager):
        self.db = db_manager

    def get_bill_status_summary(self) -> pd.DataFrame:
        """Bill outcomes by Lok Sabha term."""
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                COUNT(*) AS total_bills,
                SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) AS enacted,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'Lapsed' THEN 1 ELSE 0 END) AS lapsed,
                SUM(CASE WHEN status = 'Referred to Committee' THEN 1 ELSE 0 END) AS referred,
                ROUND(SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS passage_rate
            FROM bills
            GROUP BY lok_sabha_number
            ORDER BY lok_sabha_number
        """)

    def get_bill_type_breakdown(self) -> pd.DataFrame:
        """Distribution of bill types across terms."""
        return self.db.query_df("""
            SELECT
                bill_type,
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) AS enacted,
                ROUND(SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS passage_rate,
                ROUND(AVG(CASE WHEN days_to_pass IS NOT NULL THEN days_to_pass END), 1) AS avg_days_to_pass,
                ROUND(AVG(debate_hours), 1) AS avg_debate_hours
            FROM bills
            GROUP BY bill_type
            ORDER BY total DESC
        """)

    def get_ministry_workload(self) -> pd.DataFrame:
        """Which ministries generate the most legislation?"""
        return self.db.query_df("""
            SELECT
                ministry,
                COUNT(*) AS total_bills,
                SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) AS enacted,
                SUM(CASE WHEN status = 'Lapsed' THEN 1 ELSE 0 END) AS lapsed,
                ROUND(AVG(debate_hours), 1) AS avg_debate_hours,
                ROUND(AVG(CASE WHEN days_to_pass IS NOT NULL THEN days_to_pass END), 1) AS avg_days_to_pass
            FROM bills
            GROUP BY ministry
            ORDER BY total_bills DESC
        """)

    def get_committee_referral_rate(self) -> pd.DataFrame:
        """Track decline in committee referral rates across terms."""
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                COUNT(*) AS total_bills,
                SUM(referred_to_committee) AS referred,
                ROUND(SUM(referred_to_committee) * 100.0 / COUNT(*), 1) AS referral_rate_pct
            FROM bills
            GROUP BY lok_sabha_number
            ORDER BY lok_sabha_number
        """)

    def analyze_debate_quality(self) -> pd.DataFrame:
        """Average debate hours per bill across terms and statuses."""
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                status,
                COUNT(*) AS bill_count,
                ROUND(AVG(debate_hours), 2) AS avg_debate_hours,
                ROUND(MIN(debate_hours), 2) AS min_debate_hours,
                ROUND(MAX(debate_hours), 2) AS max_debate_hours
            FROM bills
            GROUP BY lok_sabha_number, status
            ORDER BY lok_sabha_number
        """)

    def test_debate_time_decline(self) -> dict:
        """Test whether debate hours are declining over Lok Sabha terms."""
        df = self.db.query_df("""
            SELECT lok_sabha_number, debate_hours
            FROM bills WHERE debate_hours > 0
        """)
        corr, p_value = stats.spearmanr(df['lok_sabha_number'], df['debate_hours'])
        return {
            'correlation': round(float(corr), 4),
            'p_value': round(float(p_value), 4),
            'trend': 'declining' if corr < 0 else 'increasing',
            'significant': p_value < 0.05,
            'n_bills': len(df),
        }

    def money_bill_vs_ordinary(self) -> dict:
        """Compare passage rates of Money Bills vs Ordinary Bills."""
        df = self.db.query_df("""
            SELECT bill_type,
                   CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END AS enacted
            FROM bills
            WHERE bill_type IN ('Money Bill', 'Ordinary Bill')
        """)
        money = df[df['bill_type'] == 'Money Bill']['enacted']
        ordinary = df[df['bill_type'] == 'Ordinary Bill']['enacted']

        if len(money) < 2 or len(ordinary) < 2:
            return {'error': 'insufficient data'}

        stat, p_value = stats.mannwhitneyu(money, ordinary, alternative='two-sided')
        return {
            'money_bill_passage_rate': round(float(money.mean() * 100), 1),
            'ordinary_bill_passage_rate': round(float(ordinary.mean() * 100), 1),
            'u_statistic': round(float(stat), 2),
            'p_value': round(float(p_value), 4),
            'significant_difference': p_value < 0.05,
        }
