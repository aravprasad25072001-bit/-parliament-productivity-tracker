"""Session productivity analysis for Indian Parliament."""

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


class SessionAnalysis:
    """Analyzes parliamentary session productivity metrics."""

    def __init__(self, db_manager):
        self.db = db_manager

    def get_productivity_trend(self) -> pd.DataFrame:
        """Sitting days vs scheduled days across Lok Sabha terms."""
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                SUM(scheduled_days) AS total_scheduled,
                SUM(actual_sitting_days) AS total_sitting,
                ROUND(SUM(actual_sitting_days) * 100.0 / SUM(scheduled_days), 1) AS productivity_pct,
                SUM(total_hours_worked) AS total_hours,
                SUM(hours_lost_to_disruptions) AS total_hours_lost,
                ROUND(SUM(hours_lost_to_disruptions) * 100.0 /
                    (SUM(total_hours_worked) + SUM(hours_lost_to_disruptions)), 1) AS disruption_pct
            FROM sessions
            GROUP BY lok_sabha_number
            ORDER BY lok_sabha_number
        """)

    def get_session_type_comparison(self) -> pd.DataFrame:
        """Compare productivity across Budget, Monsoon, Winter sessions."""
        return self.db.query_df("""
            SELECT
                session_type,
                COUNT(*) AS session_count,
                ROUND(AVG(actual_sitting_days), 1) AS avg_sitting_days,
                ROUND(AVG(total_hours_worked), 1) AS avg_hours,
                ROUND(AVG(hours_lost_to_disruptions), 1) AS avg_hours_lost,
                ROUND(AVG(bills_passed), 1) AS avg_bills_passed,
                ROUND(AVG(actual_sitting_days * 100.0 / scheduled_days), 1) AS avg_productivity_pct
            FROM sessions
            GROUP BY session_type
            ORDER BY avg_sitting_days DESC
        """)

    def compute_productivity_index(self) -> pd.DataFrame:
        """Compute composite productivity index per Lok Sabha.

        Index = 0.3 * sitting_ratio + 0.3 * bill_passage_rate + 0.2 * (1 - disruption_ratio) + 0.2 * hours_efficiency
        """
        df = self.db.query_df("""
            SELECT
                lok_sabha_number,
                SUM(actual_sitting_days) * 1.0 / SUM(scheduled_days) AS sitting_ratio,
                SUM(bills_passed) * 1.0 / NULLIF(SUM(bills_introduced), 0) AS bill_passage_rate,
                SUM(hours_lost_to_disruptions) * 1.0 /
                    (SUM(total_hours_worked) + SUM(hours_lost_to_disruptions)) AS disruption_ratio,
                SUM(total_hours_worked) * 1.0 / SUM(actual_sitting_days) AS hours_per_day
            FROM sessions
            GROUP BY lok_sabha_number
        """)
        # Normalize hours_per_day to 0-1 scale (target: 6 hours/day)
        df['hours_efficiency'] = (df['hours_per_day'] / 6.0).clip(0, 1)
        df['productivity_index'] = (
            0.3 * df['sitting_ratio'] +
            0.3 * df['bill_passage_rate'] +
            0.2 * (1 - df['disruption_ratio']) +
            0.2 * df['hours_efficiency']
        ).round(3)
        return df

    def compute_disruption_cost(self) -> pd.DataFrame:
        """Calculate monetary cost of parliamentary disruptions.

        Based on published estimate of Rs 2.5 lakh per minute of Parliament time.
        """
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                SUM(hours_lost_to_disruptions) AS total_hours_lost,
                ROUND(SUM(hours_lost_to_disruptions) * 60 * 2.5 / 100, 2) AS cost_crores,
                ROUND(SUM(hours_lost_to_disruptions) * 60 * 2.5 / 10000, 2) AS cost_billion_inr
            FROM sessions
            GROUP BY lok_sabha_number
            ORDER BY lok_sabha_number
        """)

    def test_productivity_decline(self) -> dict:
        """Statistical test: Is parliamentary productivity declining over time?

        Uses Spearman correlation between Lok Sabha number and productivity percentage.
        """
        df = self.db.query_df("""
            SELECT lok_sabha_number,
                   actual_sitting_days * 100.0 / scheduled_days AS productivity_pct
            FROM sessions
            ORDER BY lok_sabha_number, session_number
        """)
        corr, p_value = stats.spearmanr(df['lok_sabha_number'], df['productivity_pct'])
        return {
            'correlation': round(float(corr), 4),
            'p_value': round(float(p_value), 4),
            'trend': 'declining' if corr < 0 else 'improving',
            'significant': p_value < 0.05,
            'n_sessions': len(df),
        }

    def bills_per_sitting_day(self) -> pd.DataFrame:
        """Legislative efficiency: bills passed per sitting day."""
        return self.db.query_df("""
            SELECT
                lok_sabha_number,
                SUM(bills_passed) AS total_bills,
                SUM(actual_sitting_days) AS total_days,
                ROUND(SUM(bills_passed) * 1.0 / SUM(actual_sitting_days), 3) AS bills_per_day
            FROM sessions
            GROUP BY lok_sabha_number
            ORDER BY lok_sabha_number
        """)
