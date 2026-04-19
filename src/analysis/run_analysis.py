#!/usr/bin/env python3
"""Run analysis and print formatted report."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.database.db_manager import DatabaseManager
from src.analysis.session_analysis import SessionAnalysis
from src.analysis.bill_analysis import BillAnalysis
from src.analysis.mp_analysis import MPAnalysis
from src.analysis.party_analysis import PartyAnalysis


def print_section(title: str):
    print(f'\n{"=" * 60}')
    print(f'  {title}')
    print(f'{"=" * 60}')


def main():
    db = DatabaseManager('data/parliament.db')

    # Session Analysis
    session = SessionAnalysis(db)
    print_section('SESSION PRODUCTIVITY')

    trend = session.get_productivity_trend()
    print('\nProductivity by Lok Sabha:')
    for _, row in trend.iterrows():
        print(f'  LS-{int(row["lok_sabha_number"])}: {row["productivity_pct"]}% sitting | '
              f'{row["total_hours_lost"]:.0f}h lost | '
              f'{row["disruption_pct"]}% disrupted')

    cost = session.compute_disruption_cost()
    print('\nDisruption Cost (Rs Crores):')
    for _, row in cost.iterrows():
        print(f'  LS-{int(row["lok_sabha_number"])}: Rs {row["cost_crores"]} Cr '
              f'({row["total_hours_lost"]:.0f} hours lost)')

    index = session.compute_productivity_index()
    print('\nProductivity Index (0-1):')
    for _, row in index.iterrows():
        print(f'  LS-{int(row["lok_sabha_number"])}: {row["productivity_index"]:.3f}')

    decline_test = session.test_productivity_decline()
    print(f'\nProductivity trend test: {decline_test["trend"]} '
          f'(r={decline_test["correlation"]}, p={decline_test["p_value"]}, '
          f'{"significant" if decline_test["significant"] else "not significant"})')

    # Bill Analysis
    bill = BillAnalysis(db)
    print_section('BILL ANALYSIS')

    status = bill.get_bill_status_summary()
    print('\nBill Status by Lok Sabha:')
    for _, row in status.iterrows():
        print(f'  LS-{int(row["lok_sabha_number"])}: {int(row["total_bills"])} introduced, '
              f'{int(row["enacted"])} enacted ({row["passage_rate"]}%), '
              f'{int(row["lapsed"])} lapsed')

    committee = bill.get_committee_referral_rate()
    print('\nCommittee Referral Rate:')
    for _, row in committee.iterrows():
        print(f'  LS-{int(row["lok_sabha_number"])}: {row["referral_rate_pct"]}% referred')

    debate_test = bill.test_debate_time_decline()
    print(f'\nDebate time trend: {debate_test["trend"]} '
          f'(r={debate_test["correlation"]}, p={debate_test["p_value"]})')

    # MP Analysis
    mp = MPAnalysis(db)
    print_section('MP ANALYSIS (17th Lok Sabha)')

    gender = mp.get_gender_analysis()
    print('\nGender Representation:')
    for _, row in gender.iterrows():
        if row['lok_sabha_number'] == 17:
            print(f'  {row["gender"]}: {int(row["mp_count"])} ({row["pct"]}%), '
                  f'Attendance: {row["avg_attendance"]}%')

    gender_test = mp.test_gender_attendance_gap()
    if 'error' not in gender_test:
        print(f'\nGender attendance gap: M={gender_test["male_mean_attendance"]}% vs '
              f'F={gender_test["female_mean_attendance"]}% '
              f'(p={gender_test["p_value"]}, '
              f'{"significant" if gender_test["significant"] else "not significant"})')

    top = mp.get_top_performers(17, 5)
    print('\nTop 5 MPs (Composite Score):')
    for _, row in top.iterrows():
        print(f'  {row["name"]} ({row["party"]}, {row["state"]}): '
              f'Score={row["composite_score"]}, Att={row["avg_attendance"]}%, '
              f'Q={int(row["total_questions"])}')

    # Party Analysis
    party = PartyAnalysis(db)
    print_section('PARTY ANALYSIS (17th Lok Sabha)')

    overview = party.get_party_overview(17)
    print('\nParty Performance:')
    for _, row in overview.head(8).iterrows():
        print(f'  {row["party"]:6s} ({row["alliance"]:6s}): {int(row["seats"])} seats, '
              f'Att={row["avg_attendance"]}%, Q/MP={row["questions_per_mp"]}')

    disruptions = party.get_disruption_by_party(17)
    print('\nDisruption Leaders:')
    for _, row in disruptions.head(5).iterrows():
        print(f'  {row["party"]:6s}: {int(row["disruption_count"])} disruptions, '
              f'{row["total_hours"]:.1f}h, Rs {row["cost_crores"]} Cr')

    ruling_test = party.ruling_vs_opposition_attendance(17)
    if 'error' not in ruling_test:
        print(f'\nRuling vs Opposition: {ruling_test["ruling_alliance"]} '
              f'{ruling_test["ruling_mean_attendance"]}% vs Opp {ruling_test["opposition_mean_attendance"]}% '
              f'(p={ruling_test["p_value"]})')

    print(f'\n{"=" * 60}')
    print('  Analysis complete.')
    print(f'{"=" * 60}')


if __name__ == '__main__':
    main()
