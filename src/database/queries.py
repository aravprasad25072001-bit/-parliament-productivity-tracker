"""Analytical SQL queries for Parliament Productivity Tracker."""


class AnalyticalQueries:
    """Collection of analytical SQL queries for parliamentary data."""

    SESSION_PRODUCTIVITY = """
        SELECT
            lok_sabha_number,
            session_type,
            AVG(actual_sitting_days * 1.0 / scheduled_days) * 100 AS avg_productivity_pct,
            AVG(hours_lost_to_disruptions) AS avg_hours_lost,
            SUM(bills_passed) AS total_bills_passed,
            AVG(total_hours_worked) AS avg_hours_worked,
            COUNT(*) AS session_count
        FROM sessions
        GROUP BY lok_sabha_number, session_type
        ORDER BY lok_sabha_number, session_type
    """

    LOK_SABHA_SUMMARY = """
        SELECT
            ls.number,
            ls.pm_name,
            ls.ruling_alliance,
            COUNT(s.id) AS total_sessions,
            SUM(s.actual_sitting_days) AS total_sitting_days,
            SUM(s.total_hours_worked) AS total_hours,
            SUM(s.hours_lost_to_disruptions) AS total_hours_lost,
            SUM(s.bills_introduced) AS total_bills_introduced,
            SUM(s.bills_passed) AS total_bills_passed,
            ROUND(SUM(s.bills_passed) * 100.0 / NULLIF(SUM(s.bills_introduced), 0), 1) AS passage_rate
        FROM lok_sabha_terms ls
        JOIN sessions s ON s.lok_sabha_number = ls.number
        GROUP BY ls.number
        ORDER BY ls.number
    """

    BILL_TYPE_DISTRIBUTION = """
        SELECT
            lok_sabha_number,
            bill_type,
            COUNT(*) AS count,
            SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) AS enacted,
            ROUND(AVG(days_to_pass), 1) AS avg_days_to_pass,
            ROUND(AVG(debate_hours), 1) AS avg_debate_hours
        FROM bills
        GROUP BY lok_sabha_number, bill_type
        ORDER BY lok_sabha_number, count DESC
    """

    MINISTRY_WISE_BILLS = """
        SELECT
            ministry,
            COUNT(*) AS total_bills,
            SUM(CASE WHEN status = 'Enacted' THEN 1 ELSE 0 END) AS enacted,
            SUM(CASE WHEN status = 'Lapsed' THEN 1 ELSE 0 END) AS lapsed,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
            ROUND(AVG(days_to_pass), 1) AS avg_days_to_pass
        FROM bills
        GROUP BY ministry
        ORDER BY total_bills DESC
        LIMIT 15
    """

    PARTY_PERFORMANCE = """
        SELECT
            p.abbreviation AS party,
            COUNT(DISTINCT m.id) AS total_mps,
            ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
            COUNT(DISTINCT q.id) AS total_questions,
            ROUND(COUNT(DISTINCT q.id) * 1.0 / COUNT(DISTINCT m.id), 1) AS questions_per_mp
        FROM parties p
        JOIN members m ON m.party_id = p.id
        LEFT JOIN attendance a ON a.member_id = m.id
        LEFT JOIN questions q ON q.member_id = m.id
        WHERE m.lok_sabha_number = ?
        GROUP BY p.id
        HAVING COUNT(DISTINCT m.id) >= 5
        ORDER BY total_mps DESC
    """

    GENDER_REPRESENTATION = """
        SELECT
            lok_sabha_number,
            gender,
            COUNT(*) AS count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY lok_sabha_number), 1) AS pct
        FROM members
        GROUP BY lok_sabha_number, gender
        ORDER BY lok_sabha_number, gender
    """

    STATE_REPRESENTATION = """
        SELECT
            st.name AS state,
            st.region,
            st.lok_sabha_seats,
            st.population_millions,
            ROUND(st.lok_sabha_seats * 1.0 / st.population_millions, 2) AS seats_per_million,
            COUNT(DISTINCT m.id) AS active_mps,
            ROUND(AVG(a.attendance_pct), 1) AS avg_attendance
        FROM states st
        LEFT JOIN members m ON m.state_id = st.id AND m.lok_sabha_number = ?
        LEFT JOIN attendance a ON a.member_id = m.id
        GROUP BY st.id
        ORDER BY st.lok_sabha_seats DESC
    """

    DISRUPTION_ANALYSIS = """
        SELECT
            s.lok_sabha_number,
            s.session_type,
            COUNT(d.id) AS disruption_count,
            SUM(d.duration_minutes) AS total_minutes_lost,
            ROUND(SUM(d.duration_minutes) / 60.0, 1) AS total_hours_lost,
            ROUND(SUM(d.duration_minutes) * 2.5 / 100.0, 2) AS cost_crores
        FROM disruptions d
        JOIN sessions s ON d.session_id = s.id
        GROUP BY s.lok_sabha_number, s.session_type
        ORDER BY s.lok_sabha_number
    """

    DISRUPTION_BY_PARTY = """
        SELECT
            p.abbreviation AS party,
            COUNT(*) AS disruptions_initiated,
            SUM(d.duration_minutes) AS total_minutes,
            d.reason AS top_reason
        FROM disruptions d
        JOIN parties p ON d.initiated_by_party_id = p.id
        WHERE d.session_id IN (SELECT id FROM sessions WHERE lok_sabha_number = ?)
        GROUP BY p.id
        ORDER BY disruptions_initiated DESC
        LIMIT 10
    """

    MP_TOP_PERFORMERS = """
        SELECT
            m.name,
            p.abbreviation AS party,
            st.name AS state,
            COUNT(DISTINCT q.id) AS questions_asked,
            ROUND(AVG(a.attendance_pct), 1) AS avg_attendance
        FROM members m
        JOIN parties p ON m.party_id = p.id
        JOIN states st ON m.state_id = st.id
        LEFT JOIN questions q ON q.member_id = m.id
        LEFT JOIN attendance a ON a.member_id = m.id
        WHERE m.lok_sabha_number = ?
        GROUP BY m.id
        ORDER BY questions_asked DESC
        LIMIT 20
    """

    BILL_PASSAGE_TIMELINE = """
        SELECT
            lok_sabha_number,
            status,
            COUNT(*) AS count,
            ROUND(AVG(debate_hours), 1) AS avg_debate_hours,
            SUM(CASE WHEN referred_to_committee = 1 THEN 1 ELSE 0 END) AS committee_referrals
        FROM bills
        GROUP BY lok_sabha_number, status
        ORDER BY lok_sabha_number
    """

    QUESTION_HOUR_STATS = """
        SELECT
            s.lok_sabha_number,
            q.question_type,
            COUNT(*) AS total_questions,
            SUM(q.was_answered) AS answered,
            ROUND(SUM(q.was_answered) * 100.0 / COUNT(*), 1) AS answer_rate
        FROM questions q
        JOIN sessions s ON q.session_id = s.id
        GROUP BY s.lok_sabha_number, q.question_type
        ORDER BY s.lok_sabha_number
    """

    FIRST_TERM_VS_EXPERIENCED = """
        SELECT
            m.lok_sabha_number,
            CASE WHEN m.is_first_term = 1 THEN 'First Term' ELSE 'Experienced' END AS experience,
            COUNT(DISTINCT m.id) AS mp_count,
            ROUND(AVG(a.attendance_pct), 1) AS avg_attendance,
            ROUND(COUNT(DISTINCT q.id) * 1.0 / COUNT(DISTINCT m.id), 1) AS questions_per_mp
        FROM members m
        LEFT JOIN attendance a ON a.member_id = m.id
        LEFT JOIN questions q ON q.member_id = m.id
        GROUP BY m.lok_sabha_number, m.is_first_term
        ORDER BY m.lok_sabha_number
    """
