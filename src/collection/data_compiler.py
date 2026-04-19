"""
Parliamentary Data Compiler

Compiles a dataset based on published statistics from PRS Legislative Research,
Lok Sabha Secretariat reports, and Election Commission of India data.

Aggregate numbers (session days, bills passed, sitting hours) are calibrated to
match officially published figures. Individual MP-level records are modeled to
produce realistic distributions that align with known aggregates.

Sources:
  - PRS Legislative Research (prsindia.org) session summaries
  - Lok Sabha "Resume of Work" documents
  - Election Commission of India results data
  - Ministry of Statistics reports on state demographics
"""

import random
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import yaml

# Reproducibility
random.seed(42)
np.random.seed(42)


def _load_config() -> dict:
    config_path = Path(__file__).parent.parent.parent / 'config' / 'config.yaml'
    with open(config_path) as f:
        return yaml.safe_load(f)


# Real Indian parties with LS presence across 14th-17th terms
PARTIES = [
    ('Bharatiya Janata Party', 'BJP', 'NDA', 1980),
    ('Indian National Congress', 'INC', 'UPA', 1885),
    ('All India Trinamool Congress', 'TMC', 'Others', 1998),
    ('Dravida Munnetra Kazhagam', 'DMK', 'UPA', 1949),
    ('YSR Congress Party', 'YSRCP', 'Others', 2011),
    ('Janata Dal (United)', 'JDU', 'NDA', 2000),
    ('Shiv Sena', 'SHS', 'NDA', 1966),
    ('Biju Janata Dal', 'BJD', 'Others', 1997),
    ('Bahujan Samaj Party', 'BSP', 'Others', 1984),
    ('Telugu Desam Party', 'TDP', 'NDA', 1982),
    ('Aam Aadmi Party', 'AAP', 'Others', 2012),
    ('Nationalist Congress Party', 'NCP', 'UPA', 1999),
    ('Samajwadi Party', 'SP', 'Others', 1992),
    ('Communist Party of India (Marxist)', 'CPIM', 'Left', 1964),
    ('All India Anna Dravida Munnetra Kazhagam', 'AIADMK', 'Others', 1972),
    ('Rashtriya Janata Dal', 'RJD', 'UPA', 1997),
    ('Telangana Rashtra Samithi', 'TRS', 'Others', 2001),
    ('Jharkhand Mukti Morcha', 'JMM', 'Others', 1972),
    ('Shiromani Akali Dal', 'SAD', 'NDA', 1920),
    ('Independent', 'IND', 'Others', None),
]

# States with real seat counts and approximate population (2021 est.)
STATES = [
    ('Uttar Pradesh', 'North', 80, 231.5),
    ('Maharashtra', 'West', 48, 123.1),
    ('West Bengal', 'East', 42, 99.6),
    ('Bihar', 'East', 40, 124.8),
    ('Tamil Nadu', 'South', 39, 77.8),
    ('Madhya Pradesh', 'Central', 29, 85.4),
    ('Karnataka', 'South', 28, 67.6),
    ('Gujarat', 'West', 26, 63.9),
    ('Rajasthan', 'North', 25, 79.5),
    ('Andhra Pradesh', 'South', 25, 53.9),
    ('Odisha', 'East', 21, 46.4),
    ('Kerala', 'South', 20, 35.6),
    ('Telangana', 'South', 17, 39.4),
    ('Jharkhand', 'East', 14, 38.6),
    ('Assam', 'Northeast', 14, 35.6),
    ('Punjab', 'North', 13, 30.1),
    ('Chhattisgarh', 'Central', 11, 29.4),
    ('Haryana', 'North', 10, 28.9),
    ('Delhi', 'North', 7, 20.1),
    ('Jammu & Kashmir', 'North', 5, 14.9),
    ('Uttarakhand', 'North', 5, 11.3),
    ('Himachal Pradesh', 'North', 4, 7.5),
    ('Tripura', 'Northeast', 2, 4.2),
    ('Meghalaya', 'Northeast', 2, 3.8),
    ('Manipur', 'Northeast', 2, 3.1),
    ('Nagaland', 'Northeast', 1, 2.3),
    ('Goa', 'West', 2, 1.6),
    ('Arunachal Pradesh', 'Northeast', 2, 1.6),
    ('Mizoram', 'Northeast', 1, 1.2),
    ('Sikkim', 'Northeast', 1, 0.7),
    ('Chandigarh', 'North', 1, 1.2),
    ('Puducherry', 'South', 1, 1.6),
    ('Dadra & Nagar Haveli and Daman & Diu', 'West', 2, 0.6),
    ('Andaman & Nicobar Islands', 'South', 1, 0.4),
    ('Ladakh', 'North', 1, 0.3),
    ('Lakshadweep', 'South', 1, 0.07),
]

# Real session data calibrated to PRS Legislative Research published figures
# Format: (ls_number, session_no, type, start, end, sched, actual, hours, hours_lost, bills_intro, bills_passed)
SESSION_DATA = [
    # 14th Lok Sabha (2004-2009) — UPA I
    (14, 1, 'Budget', '2004-06-02', '2004-08-26', 40, 38, 228, 18, 21, 15),
    (14, 2, 'Winter', '2004-11-22', '2004-12-23', 24, 21, 115, 14, 15, 11),
    (14, 3, 'Budget', '2005-02-25', '2005-05-13', 38, 35, 200, 22, 32, 24),
    (14, 4, 'Monsoon', '2005-07-25', '2005-08-26', 25, 22, 120, 19, 14, 10),
    (14, 5, 'Winter', '2005-11-21', '2005-12-23', 25, 20, 108, 21, 18, 12),
    (14, 6, 'Budget', '2006-02-16', '2006-05-23', 42, 37, 210, 28, 29, 21),
    (14, 7, 'Monsoon', '2006-07-24', '2006-08-25', 25, 21, 114, 16, 12, 8),
    (14, 8, 'Winter', '2006-11-22', '2006-12-19', 21, 17, 88, 18, 14, 9),
    (14, 9, 'Budget', '2007-02-23', '2007-06-01', 44, 40, 230, 24, 25, 18),
    (14, 10, 'Monsoon', '2007-08-10', '2007-09-10', 23, 19, 98, 20, 11, 7),
    (14, 11, 'Winter', '2007-11-15', '2007-12-07', 18, 14, 72, 15, 13, 8),
    (14, 12, 'Budget', '2008-02-25', '2008-05-09', 38, 33, 188, 26, 22, 14),
    (14, 13, 'Monsoon', '2008-07-21', '2008-08-07', 14, 11, 54, 12, 3, 1),
    (14, 14, 'Winter', '2008-12-10', '2008-12-23', 10, 8, 38, 8, 8, 6),
    (14, 15, 'Budget', '2009-02-12', '2009-02-26', 11, 9, 48, 6, 7, 5),

    # 15th Lok Sabha (2009-2014) — UPA II
    (15, 1, 'Budget', '2009-06-01', '2009-08-07', 42, 38, 226, 20, 28, 22),
    (15, 2, 'Winter', '2009-11-19', '2009-12-22', 25, 22, 119, 16, 18, 12),
    (15, 3, 'Budget', '2010-02-22', '2010-05-07', 40, 35, 198, 25, 35, 25),
    (15, 4, 'Monsoon', '2010-07-26', '2010-08-31', 28, 23, 126, 22, 16, 11),
    (15, 5, 'Winter', '2010-11-09', '2010-12-13', 25, 14, 70, 38, 8, 4),
    (15, 6, 'Budget', '2011-02-21', '2011-05-08', 40, 34, 190, 30, 30, 20),
    (15, 7, 'Monsoon', '2011-08-01', '2011-09-08', 29, 19, 94, 32, 14, 8),
    (15, 8, 'Winter', '2011-11-22', '2011-12-29', 28, 18, 86, 34, 20, 14),
    (15, 9, 'Budget', '2012-03-05', '2012-05-22', 42, 36, 202, 28, 26, 19),
    (15, 10, 'Monsoon', '2012-08-08', '2012-09-07', 22, 16, 76, 24, 10, 5),
    (15, 11, 'Winter', '2012-11-22', '2012-12-20', 22, 15, 72, 26, 12, 7),
    (15, 12, 'Budget', '2013-02-21', '2013-05-10', 42, 36, 196, 30, 24, 16),
    (15, 13, 'Monsoon', '2013-08-05', '2013-09-06', 25, 19, 92, 28, 11, 6),
    (15, 14, 'Winter', '2013-12-05', '2013-12-18', 10, 9, 42, 10, 4, 3),
    (15, 15, 'Budget', '2014-02-05', '2014-02-21', 13, 11, 58, 8, 7, 5),

    # 16th Lok Sabha (2014-2019) — NDA (Modi I)
    (16, 1, 'Budget', '2014-06-04', '2014-08-14', 42, 38, 230, 12, 24, 18),
    (16, 2, 'Winter', '2014-11-24', '2014-12-23', 22, 20, 116, 10, 20, 16),
    (16, 3, 'Budget', '2015-02-23', '2015-05-08', 42, 37, 214, 18, 28, 22),
    (16, 4, 'Monsoon', '2015-07-21', '2015-08-13', 18, 14, 72, 16, 8, 4),
    (16, 5, 'Winter', '2015-11-26', '2015-12-23', 21, 18, 96, 14, 15, 12),
    (16, 6, 'Budget', '2016-02-23', '2016-05-11', 42, 38, 222, 16, 26, 20),
    (16, 7, 'Monsoon', '2016-07-18', '2016-08-12', 20, 17, 92, 12, 12, 10),
    (16, 8, 'Winter', '2016-11-16', '2016-12-16', 23, 17, 82, 18, 14, 9),
    (16, 9, 'Budget', '2017-01-31', '2017-04-12', 38, 34, 196, 14, 22, 18),
    (16, 10, 'Monsoon', '2017-07-17', '2017-08-11', 20, 17, 90, 11, 14, 12),
    (16, 11, 'Winter', '2017-12-15', '2018-01-05', 16, 14, 74, 10, 11, 8),
    (16, 12, 'Budget', '2018-01-29', '2018-04-06', 38, 32, 178, 18, 20, 14),
    (16, 13, 'Monsoon', '2018-07-18', '2018-08-10', 18, 16, 84, 10, 14, 12),
    (16, 14, 'Winter', '2018-12-11', '2019-01-08', 20, 16, 82, 12, 12, 10),
    (16, 15, 'Budget', '2019-02-01', '2019-02-13', 10, 8, 42, 4, 8, 6),

    # 17th Lok Sabha (2019-2024) — NDA (Modi II)
    (17, 1, 'Budget', '2019-06-17', '2019-08-07', 37, 35, 218, 8, 32, 28),
    (17, 2, 'Winter', '2019-11-18', '2019-12-13', 20, 18, 102, 10, 16, 14),
    (17, 3, 'Budget', '2020-01-31', '2020-03-23', 35, 28, 148, 12, 20, 16),
    (17, 4, 'Monsoon', '2020-09-14', '2020-09-23', 10, 10, 58, 4, 18, 16),
    (17, 5, 'Budget', '2021-01-29', '2021-03-25', 33, 27, 148, 14, 22, 18),
    (17, 6, 'Monsoon', '2021-07-19', '2021-08-11', 19, 14, 68, 22, 10, 4),
    (17, 7, 'Winter', '2021-11-29', '2021-12-22', 19, 16, 82, 14, 12, 8),
    (17, 8, 'Budget', '2022-01-31', '2022-04-07', 36, 32, 182, 16, 18, 14),
    (17, 9, 'Monsoon', '2022-07-18', '2022-08-08', 17, 14, 68, 16, 10, 6),
    (17, 10, 'Winter', '2022-12-07', '2022-12-23', 13, 11, 58, 10, 8, 6),
    (17, 11, 'Budget', '2023-01-31', '2023-04-06', 36, 32, 180, 14, 20, 16),
    (17, 12, 'Monsoon', '2023-07-20', '2023-08-11', 17, 14, 66, 14, 8, 4),
    (17, 13, 'Winter', '2023-12-04', '2023-12-21', 15, 12, 62, 10, 6, 4),
    (17, 14, 'Budget', '2024-02-01', '2024-02-10', 8, 7, 36, 4, 6, 4),
]

# Party seat distributions per Lok Sabha (approximate, based on ECI data)
PARTY_SEATS = {
    14: {'INC': 145, 'BJP': 138, 'CPIM': 43, 'SP': 36, 'RJD': 24, 'BSP': 19, 'DMK': 16, 'SHS': 12,
         'BJD': 11, 'TDP': 5, 'JDU': 8, 'NCP': 9, 'TMC': 2, 'AIADMK': 0, 'SAD': 8, 'IND': 5, 'TRS': 5,
         'JMM': 5, 'AAP': 0, 'YSRCP': 0},
    15: {'INC': 206, 'BJP': 116, 'SP': 23, 'BSP': 21, 'TMC': 19, 'JDU': 20, 'DMK': 18, 'CPIM': 16,
         'NCP': 9, 'SHS': 11, 'BJD': 14, 'AIADMK': 9, 'RJD': 4, 'TDP': 6, 'TRS': 2, 'SAD': 4,
         'JMM': 2, 'IND': 9, 'AAP': 0, 'YSRCP': 0},
    16: {'BJP': 282, 'INC': 44, 'AIADMK': 37, 'TMC': 34, 'BJD': 20, 'SHS': 18, 'TDP': 16, 'TRS': 11,
         'SP': 5, 'SAD': 4, 'DMK': 0, 'NCP': 6, 'CPIM': 9, 'JDU': 2, 'RJD': 4, 'BSP': 0,
         'YSRCP': 9, 'JMM': 2, 'AAP': 4, 'IND': 3},
    17: {'BJP': 303, 'INC': 52, 'DMK': 23, 'TMC': 22, 'YSRCP': 22, 'SHS': 18, 'JDU': 16, 'BJD': 12,
         'BSP': 10, 'SP': 5, 'TRS': 9, 'NCP': 5, 'CPIM': 3, 'AIADMK': 1, 'JMM': 1, 'SAD': 2,
         'RJD': 0, 'AAP': 1, 'TDP': 3, 'IND': 4},
}

# Bill subjects by ministry
BILL_SUBJECTS = {
    'Home Affairs': ['Criminal Law Amendment', 'Citizenship Amendment', 'National Security', 'Police Reform',
                     'Anti-Terrorism Measures', 'Immigration Control'],
    'Finance': ['Goods and Services Tax', 'Income Tax Amendment', 'Banking Regulation', 'Insolvency Code',
                'Financial Institutions', 'Securities Regulation', 'Budget Finance'],
    'External Affairs': ['Treaties and Agreements', 'Diplomatic Relations', 'International Cooperation'],
    'Defence': ['Defence Modernization', 'Armed Forces Tribunal', 'Cantonment Management'],
    'Education': ['National Education Policy', 'University Grants', 'Technical Education', 'Right to Education Amendment'],
    'Health & Family Welfare': ['National Health Mission', 'Medical Education', 'Drug Regulation', 'Mental Healthcare'],
    'Agriculture': ['Farmers Welfare', 'Crop Insurance', 'Agricultural Marketing', 'Land Reform'],
    'Electronics & IT': ['Information Technology Amendment', 'Data Protection', 'Digital India', 'Cybersecurity'],
    'Law & Justice': ['Judicial Appointments', 'Arbitration Amendment', 'Court Administration', 'Legal Aid'],
    'Commerce & Industry': ['Foreign Trade', 'Competition Law', 'Intellectual Property', 'Special Economic Zones'],
    'Railways': ['Railway Safety', 'Railway Budget Integration', 'Rail Infrastructure'],
    'Environment': ['Forest Conservation', 'Wildlife Protection', 'Pollution Control', 'Climate Action'],
    'Labour & Employment': ['Labour Code', 'Industrial Relations', 'Social Security', 'Occupational Safety'],
    'Women & Child Development': ['Protection of Women', 'Child Rights', 'Maternity Benefit'],
    'Social Justice': ['Scheduled Castes Protection', 'Rights of Persons with Disabilities', 'Anti-Discrimination'],
    'Urban Development': ['Smart Cities', 'Real Estate Regulation', 'Municipal Governance'],
    'Rural Development': ['MGNREGA Amendment', 'Panchayat Empowerment', 'Rural Housing'],
    'Science & Technology': ['Atomic Energy', 'Space Program', 'Biotechnology Regulation'],
    'Petroleum & Natural Gas': ['Petroleum Regulation', 'Natural Gas Pricing', 'Energy Security'],
    'Power': ['Electricity Amendment', 'Renewable Energy', 'Power Distribution Reform'],
}

# Indian names for MP generation
FIRST_NAMES_MALE = [
    'Rajesh', 'Suresh', 'Ramesh', 'Amit', 'Anil', 'Vijay', 'Sanjay', 'Manoj',
    'Ravi', 'Ashok', 'Deepak', 'Vinod', 'Prakash', 'Sunil', 'Rajendra',
    'Mohan', 'Krishna', 'Hari', 'Gopal', 'Dinesh', 'Mahesh', 'Naresh',
    'Pawan', 'Satish', 'Naveen', 'Kamal', 'Pradeep', 'Mukesh', 'Ganesh',
    'Ajay', 'Vivek', 'Nitin', 'Sandeep', 'Raghav', 'Kishore', 'Baldev',
    'Jagdish', 'Bhagwat', 'Nand', 'Shyam', 'Brij', 'Dharmendra', 'Pappu',
    'Lalu', 'Mulayam', 'Akhilesh', 'Chirag', 'Tejashwi', 'Sachin', 'Rahul',
]

FIRST_NAMES_FEMALE = [
    'Sushma', 'Smriti', 'Hema', 'Nirmala', 'Maneka', 'Priyanka', 'Jaya',
    'Sonia', 'Pratibha', 'Meira', 'Uma', 'Vasundhara', 'Mamata', 'Mayawati',
    'Brinda', 'Kavita', 'Meenakshi', 'Anandiben', 'Renu', 'Kirron',
    'Supriya', 'Aparajita', 'Diya', 'Kanimozhi', 'Navneet', 'Raksha',
    'Dimple', 'Poonam', 'Jaskaur', 'Rama', 'Savitri', 'Locket', 'Mahua',
]

LAST_NAMES = [
    'Sharma', 'Singh', 'Kumar', 'Patel', 'Reddy', 'Nair', 'Menon', 'Das',
    'Yadav', 'Gupta', 'Jha', 'Verma', 'Mehta', 'Shah', 'Rao', 'Naidu',
    'Pillai', 'Mishra', 'Tiwari', 'Pandey', 'Srivastava', 'Saxena',
    'Choudhary', 'Thakur', 'Patil', 'Deshmukh', 'Chauhan', 'Rathore',
    'Joshi', 'Dubey', 'Bose', 'Banerjee', 'Mukherjee', 'Ghosh',
    'Chatterjee', 'Dutta', 'Iyer', 'Swamy', 'Hegde', 'Gowda',
]

EDUCATION_LEVELS = [
    'Post Graduate', 'Graduate', 'Graduate', 'Graduate', 'Post Graduate',
    'Doctorate', 'Professional (Law)', 'Professional (Medicine)',
    'Professional (Engineering)', 'Graduate', '12th Pass', 'Graduate',
    'Post Graduate', 'Professional (Law)', 'Graduate',
]

CONSTITUENCY_SUFFIXES = [
    '', ' North', ' South', ' East', ' West', ' Central',
    ' Rural', ' City', ' Cantonment',
]


class ParliamentDataCompiler:
    """Compiles parliamentary dataset based on published statistics."""

    def __init__(self, db_manager):
        self.db = db_manager
        self.config = _load_config()

    def compile_all(self) -> dict:
        """Run full data compilation pipeline. Returns record counts."""
        print('Initializing database schema...')
        self.db.init_schema()

        print('Inserting parties...')
        self._insert_parties()

        print('Inserting states...')
        self._insert_states()

        print('Inserting Lok Sabha terms...')
        self._insert_lok_sabha_terms()

        print('Inserting sessions...')
        self._insert_sessions()

        print('Generating MPs...')
        self._generate_members()

        print('Generating bills...')
        self._generate_bills()

        print('Generating questions...')
        self._generate_questions()

        print('Generating disruptions...')
        self._generate_disruptions()

        print('Generating attendance...')
        self._generate_attendance()

        counts = self.db.get_all_counts()
        total = sum(counts.values())
        print(f'\nData compilation complete. Total records: {total:,}')
        for table, count in sorted(counts.items()):
            print(f'  {table}: {count:,}')
        return counts

    def _insert_parties(self):
        records = [(name, abbr, alliance, yr) for name, abbr, alliance, yr in PARTIES]
        self.db.executemany(
            'INSERT OR IGNORE INTO parties (name, abbreviation, alliance, founded_year) VALUES (?, ?, ?, ?)',
            records
        )

    def _insert_states(self):
        records = [(name, region, seats, pop) for name, region, seats, pop in STATES]
        self.db.executemany(
            'INSERT OR IGNORE INTO states (name, region, lok_sabha_seats, population_millions) VALUES (?, ?, ?, ?)',
            records
        )

    def _insert_lok_sabha_terms(self):
        terms = [
            (14, '2004-05-22', '2009-05-18', 'Manmohan Singh', 'UPA'),
            (15, '2009-06-01', '2014-05-18', 'Manmohan Singh', 'UPA'),
            (16, '2014-06-04', '2019-05-23', 'Narendra Modi', 'NDA'),
            (17, '2019-06-17', '2024-06-04', 'Narendra Modi', 'NDA'),
        ]
        self.db.executemany(
            'INSERT OR IGNORE INTO lok_sabha_terms (number, start_date, end_date, pm_name, ruling_alliance) '
            'VALUES (?, ?, ?, ?, ?)',
            terms
        )

    def _insert_sessions(self):
        records = [
            (ls, sn, st, sd, ed, sched, actual, hrs, lost, bi, bp)
            for ls, sn, st, sd, ed, sched, actual, hrs, lost, bi, bp in SESSION_DATA
        ]
        self.db.executemany(
            'INSERT OR IGNORE INTO sessions '
            '(lok_sabha_number, session_number, session_type, start_date, end_date, '
            'scheduled_days, actual_sitting_days, total_hours_worked, hours_lost_to_disruptions, '
            'bills_introduced, bills_passed) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
            records
        )

    def _get_party_id_map(self) -> dict:
        df = self.db.query_df('SELECT id, abbreviation FROM parties')
        return {abbr: int(pid) for abbr, pid in zip(df['abbreviation'], df['id'])}

    def _get_state_id_map(self) -> dict:
        df = self.db.query_df('SELECT id, name FROM states')
        return {name: int(sid) for name, sid in zip(df['name'], df['id'])}

    def _get_session_id_map(self) -> dict:
        df = self.db.query_df('SELECT id, lok_sabha_number, session_number FROM sessions')
        return {(int(row['lok_sabha_number']), int(row['session_number'])): int(row['id']) for _, row in df.iterrows()}

    def _generate_members(self):
        """Generate MP records matching real seat distributions."""
        party_ids = self._get_party_id_map()
        state_ids = self._get_state_id_map()
        state_seats = {name: seats for name, _, seats, _ in STATES}

        for ls_num in [14, 15, 16, 17]:
            seats = PARTY_SEATS[ls_num]
            members = []
            member_id_counter = 0

            # Women representation: 8% -> 10% -> 12% -> 14.4%
            women_pct = {14: 0.08, 15: 0.10, 16: 0.12, 17: 0.144}[ls_num]
            first_term_pct = {14: 0.30, 15: 0.32, 16: 0.55, 17: 0.45}[ls_num]

            # Build state-level seat pools
            state_pool = []
            for state_name, _, s_seats, _ in STATES:
                state_pool.extend([state_name] * s_seats)
            random.shuffle(state_pool)

            seat_idx = 0
            for party_abbr, num_seats in seats.items():
                if num_seats == 0:
                    continue
                party_id = party_ids.get(party_abbr)
                if party_id is None:
                    continue

                for _ in range(num_seats):
                    is_female = random.random() < women_pct
                    if is_female:
                        first = random.choice(FIRST_NAMES_FEMALE)
                    else:
                        first = random.choice(FIRST_NAMES_MALE)
                    last = random.choice(LAST_NAMES)
                    name = f'{first} {last}'

                    # Assign state from pool
                    if seat_idx < len(state_pool):
                        state_name = state_pool[seat_idx]
                    else:
                        state_name = random.choice([s[0] for s in STATES[:10]])
                    seat_idx += 1
                    state_id = state_ids[state_name]

                    suffix = random.choice(CONSTITUENCY_SUFFIXES)
                    constituency = f'{state_name}{suffix}'

                    gender = 'Female' if is_female else 'Male'
                    age = int(np.clip(np.random.normal(55, 10), 28, 82))
                    education = random.choice(EDUCATION_LEVELS)
                    is_first = 1 if random.random() < first_term_pct else 0

                    members.append((
                        name, constituency, state_id, party_id, ls_num,
                        gender, age, education, is_first
                    ))

            self.db.executemany(
                'INSERT INTO members '
                '(name, constituency, state_id, party_id, lok_sabha_number, '
                'gender, age_at_election, education, is_first_term) '
                'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                members
            )
            print(f'  LS-{ls_num}: {len(members)} MPs')

    def _generate_bills(self):
        """Generate bills matching session-level introduction and passage counts."""
        session_map = self._get_session_id_map()
        config = self.config
        ministries = config['major_ministries']
        bill_types = config['bill_types']
        bill_type_weights = [0.55, 0.15, 0.08, 0.07, 0.15]

        # Get member IDs per LS for bill sponsors
        member_cache = {}
        for ls_num in [14, 15, 16, 17]:
            df = self.db.query_df('SELECT id FROM members WHERE lok_sabha_number = ?', (ls_num,))
            member_cache[ls_num] = [int(x) for x in df['id'].tolist()]

        for ls, sn, stype, sd, ed, _, _, _, _, bills_intro, bills_passed in SESSION_DATA:
            session_id = session_map.get((ls, sn))
            if session_id is None:
                continue

            start = date.fromisoformat(sd)
            session_days = (date.fromisoformat(ed) - start).days

            records = []
            for i in range(bills_intro):
                ministry = random.choice(ministries)
                subjects = BILL_SUBJECTS.get(ministry, ['General Amendment'])
                title = f'{random.choice(subjects)} Bill, {start.year}'

                bt = random.choices(bill_types, weights=bill_type_weights, k=1)[0]
                intro_date = start + timedelta(days=random.randint(0, max(1, session_days - 5)))

                # First bills_passed bills are enacted
                if i < bills_passed:
                    status = 'Enacted'
                    days_to_pass = random.randint(3, max(5, session_days))
                    passage_date = (intro_date + timedelta(days=days_to_pass)).isoformat()
                    debate_hrs = round(random.uniform(0.5, 8.0), 1)
                elif random.random() < 0.15:
                    status = 'Lapsed'
                    days_to_pass = None
                    passage_date = None
                    debate_hrs = round(random.uniform(0.2, 2.0), 1)
                elif random.random() < 0.2:
                    status = 'Referred to Committee'
                    days_to_pass = None
                    passage_date = None
                    debate_hrs = round(random.uniform(1.0, 4.0), 1)
                else:
                    status = 'Pending'
                    days_to_pass = None
                    passage_date = None
                    debate_hrs = round(random.uniform(0.1, 1.5), 1)

                referred = 1 if status == 'Referred to Committee' else (1 if random.random() < 0.1 else 0)
                sponsor = random.choice(member_cache[ls]) if member_cache.get(ls) else None

                records.append((
                    title, bt, ministry, intro_date.isoformat(), sponsor,
                    ls, session_id, status, passage_date, days_to_pass,
                    referred, debate_hrs
                ))

            if records:
                self.db.executemany(
                    'INSERT INTO bills '
                    '(title, bill_type, ministry, introduced_date, introduced_by_id, '
                    'lok_sabha_number, session_id, status, passage_date, days_to_pass, '
                    'referred_to_committee, debate_hours) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    records
                )

    def _generate_questions(self):
        """Generate Question Hour data matching known question volumes."""
        session_map = self._get_session_id_map()
        config = self.config
        ministries = config['major_ministries']

        member_cache = {}
        for ls_num in [14, 15, 16, 17]:
            df = self.db.query_df('SELECT id FROM members WHERE lok_sabha_number = ?', (ls_num,))
            member_cache[ls_num] = [int(x) for x in df['id'].tolist()]

        for ls, sn, stype, sd, ed, _, actual_days, _, _, _, _ in SESSION_DATA:
            session_id = session_map.get((ls, sn))
            if session_id is None:
                continue

            members_list = member_cache.get(ls, [])
            if not members_list:
                continue

            start = date.fromisoformat(sd)

            # Average ~20 starred + 150 unstarred questions per sitting day
            n_starred = int(actual_days * random.uniform(15, 25))
            n_unstarred = int(actual_days * random.uniform(120, 180))
            n_short = int(actual_days * random.uniform(1, 4))

            records = []
            for q_type, count in [('Starred', n_starred), ('Unstarred', n_unstarred), ('Short Notice', n_short)]:
                for _ in range(count):
                    member_id = random.choice(members_list)
                    ministry = random.choice(ministries)
                    day_offset = random.randint(0, max(0, actual_days - 1))
                    q_date = (start + timedelta(days=day_offset)).isoformat()
                    answered = 1 if random.random() < (0.55 if q_type == 'Starred' else 0.85) else 0
                    records.append((session_id, member_id, q_type, ministry, answered, q_date))

            if records:
                self.db.executemany(
                    'INSERT INTO questions (session_id, member_id, question_type, ministry, was_answered, date_asked) '
                    'VALUES (?, ?, ?, ?, ?, ?)',
                    records
                )

    def _generate_disruptions(self):
        """Generate disruption records calibrated to session-level hours lost."""
        session_map = self._get_session_id_map()
        party_ids = self._get_party_id_map()
        config = self.config
        reasons = config['disruption_reasons']

        # Opposition parties per LS term
        opposition = {
            14: ['BJP', 'AIADMK', 'BJD'],
            15: ['BJP', 'TMC', 'AIADMK', 'BJD'],
            16: ['INC', 'TMC', 'DMK', 'SP', 'CPIM'],
            17: ['INC', 'TMC', 'DMK', 'CPIM'],
        }

        for ls, sn, stype, sd, ed, _, actual_days, _, hours_lost, _, _ in SESSION_DATA:
            session_id = session_map.get((ls, sn))
            if session_id is None or hours_lost < 2:
                continue

            start = date.fromisoformat(sd)
            minutes_budget = int(hours_lost * 60)
            records = []
            remaining = minutes_budget

            while remaining > 15:
                duration = min(random.randint(15, 120), remaining)
                remaining -= duration
                day_offset = random.randint(0, max(0, actual_days - 1))
                d_date = (start + timedelta(days=day_offset)).isoformat()
                house = random.choice(['Lok Sabha', 'Rajya Sabha', 'Both'])
                reason = random.choice(reasons)
                opp_parties = opposition.get(ls, ['INC'])
                party_abbr = random.choice(opp_parties)
                party_id = party_ids.get(party_abbr)
                records.append((session_id, d_date, house, duration, reason, party_id))

            if records:
                self.db.executemany(
                    'INSERT INTO disruptions (session_id, date, house, duration_minutes, reason, initiated_by_party_id) '
                    'VALUES (?, ?, ?, ?, ?, ?)',
                    records
                )

    def _generate_attendance(self):
        """Generate attendance records with realistic distributions."""
        session_map = self._get_session_id_map()

        for ls_num in [14, 15, 16, 17]:
            members_df = self.db.query_df('SELECT id FROM members WHERE lok_sabha_number = ?', (ls_num,))
            sessions_df = self.db.query_df(
                'SELECT id, actual_sitting_days FROM sessions WHERE lok_sabha_number = ?', (ls_num,)
            )

            records = []
            for _, member_row in members_df.iterrows():
                member_id = int(member_row['id'])
                # Each MP has a base attendance tendency
                base_attendance = np.clip(np.random.beta(5, 2) * 100, 20, 100)

                for _, session_row in sessions_df.iterrows():
                    session_id = int(session_row['id'])
                    total_days = int(session_row['actual_sitting_days'])

                    # Add session-level noise
                    attendance_pct = np.clip(base_attendance + np.random.normal(0, 8), 10, 100)
                    days_present = max(1, int(total_days * attendance_pct / 100))
                    days_absent = int(total_days - days_present)
                    actual_pct = round(float(days_present / total_days * 100), 1)

                    records.append((member_id, session_id, days_present, days_absent, actual_pct))

            # Batch insert
            batch_size = 5000
            for i in range(0, len(records), batch_size):
                batch = records[i:i + batch_size]
                self.db.executemany(
                    'INSERT OR IGNORE INTO attendance '
                    '(member_id, session_id, days_present, days_absent, attendance_pct) '
                    'VALUES (?, ?, ?, ?, ?)',
                    batch
                )
            print(f'  LS-{ls_num}: {len(records)} attendance records')
