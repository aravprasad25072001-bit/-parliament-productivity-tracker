"""Streamlit Dashboard for Parliament Productivity Tracker."""

import sys
from pathlib import Path

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.database.db_manager import DatabaseManager
from src.analysis.session_analysis import SessionAnalysis
from src.analysis.bill_analysis import BillAnalysis
from src.analysis.mp_analysis import MPAnalysis
from src.analysis.party_analysis import PartyAnalysis

st.set_page_config(
    page_title='Parliament Productivity Tracker',
    page_icon='',
    layout='wide',
    initial_sidebar_state='expanded',
)

# Custom CSS
st.markdown("""
<style>
    .stMetric { background: #1a1a2e; padding: 12px; border-radius: 8px; border: 1px solid #16213e; }
    .main .block-container { padding-top: 1rem; max-width: 1200px; }
    h1, h2, h3 { color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)

DB_PATH = Path(__file__).parent.parent / 'data' / 'parliament.db'

# Auto-initialize database if missing (needed for Streamlit Cloud)
if not DB_PATH.exists():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    _db = DatabaseManager(str(DB_PATH))
    _db.reset_database()
    from src.collection.data_compiler import ParliamentDataCompiler
    from src.pipeline.etl import ETLPipeline
    compiler = ParliamentDataCompiler(_db)
    compiler.compile_all()
    ETLPipeline(_db).export_all()
    del _db, compiler

DB_PATH = str(DB_PATH)

# Data methodology disclosure
st.sidebar.markdown("""
---
**Data Note**: Session-level aggregates are calibrated to
[PRS Legislative Research](https://prsindia.org) published statistics.
Individual MP records are modeled to produce realistic distributions.
See `METHODOLOGY.md` for details.
""")


@st.cache_resource
def get_db():
    return DatabaseManager(DB_PATH)


@st.cache_data(ttl=3600)
def load_session_data():
    db = get_db()
    return SessionAnalysis(db).get_productivity_trend()


@st.cache_data(ttl=3600)
def load_session_type():
    db = get_db()
    return SessionAnalysis(db).get_session_type_comparison()


@st.cache_data(ttl=3600)
def load_productivity_index():
    db = get_db()
    return SessionAnalysis(db).compute_productivity_index()


@st.cache_data(ttl=3600)
def load_disruption_cost():
    db = get_db()
    return SessionAnalysis(db).compute_disruption_cost()


@st.cache_data(ttl=3600)
def load_bill_status():
    db = get_db()
    return BillAnalysis(db).get_bill_status_summary()


@st.cache_data(ttl=3600)
def load_bill_types():
    db = get_db()
    return BillAnalysis(db).get_bill_type_breakdown()


@st.cache_data(ttl=3600)
def load_ministry_workload():
    db = get_db()
    return BillAnalysis(db).get_ministry_workload()


@st.cache_data(ttl=3600)
def load_gender_data():
    db = get_db()
    return MPAnalysis(db).get_gender_analysis()


@st.cache_data(ttl=3600)
def load_party_overview(_ls):
    db = get_db()
    return PartyAnalysis(db).get_party_overview(_ls)


@st.cache_data(ttl=3600)
def load_disruption_by_party(_ls):
    db = get_db()
    return PartyAnalysis(db).get_disruption_by_party(_ls)


@st.cache_data(ttl=3600)
def load_attendance_by_party(_ls):
    db = get_db()
    return MPAnalysis(db).get_attendance_by_party(_ls)


@st.cache_data(ttl=3600)
def load_top_performers(_ls):
    db = get_db()
    return MPAnalysis(db).get_top_performers(_ls, 20)


@st.cache_data(ttl=3600)
def load_state_participation(_ls):
    db = get_db()
    return MPAnalysis(db).get_state_wise_participation(_ls)


@st.cache_data(ttl=3600)
def load_age_distribution(_ls):
    db = get_db()
    return MPAnalysis(db).get_age_distribution(_ls)


@st.cache_data(ttl=3600)
def load_committee_rate():
    db = get_db()
    return BillAnalysis(db).get_committee_referral_rate()


@st.cache_data(ttl=3600)
def load_alliance_comparison():
    db = get_db()
    return PartyAnalysis(db).get_alliance_comparison()


@st.cache_data(ttl=3600)
def load_first_term():
    db = get_db()
    return MPAnalysis(db).get_first_term_analysis()


# Sidebar navigation
st.sidebar.title('Parliament Tracker')
page = st.sidebar.radio('Navigate', [
    'Overview',
    'Session Productivity',
    'Bill Analysis',
    'MP Performance',
    'Party Analytics',
])

ls_options = {
    '14th (2004-09, UPA-I)': 14,
    '15th (2009-14, UPA-II)': 15,
    '16th (2014-19, NDA-I)': 16,
    '17th (2019-24, NDA-II)': 17,
}

if page != 'Overview' and page != 'Session Productivity':
    selected_ls_label = st.sidebar.selectbox('Lok Sabha Term', list(ls_options.keys()), index=3)
    selected_ls = ls_options[selected_ls_label]
else:
    selected_ls = 17


# ─── PAGE: OVERVIEW ───
if page == 'Overview':
    st.title('Indian Parliament Productivity Tracker')
    st.markdown('*Comprehensive analysis of legislative performance across the 14th to 17th Lok Sabha (2004-2024)*')

    db = get_db()
    counts = db.get_all_counts()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric('Total Records', f'{sum(counts.values()):,}')
    col2.metric('Sessions Analyzed', counts.get('sessions', 0))
    col3.metric('Bills Tracked', counts.get('bills', 0))
    col4.metric('MPs Profiled', counts.get('members', 0))

    col5, col6, col7, col8 = st.columns(4)
    col5.metric('Questions', f'{counts.get("questions", 0):,}')
    col6.metric('Disruptions', counts.get('disruptions', 0))
    col7.metric('Attendance Records', f'{counts.get("attendance", 0):,}')
    col8.metric('Lok Sabha Terms', counts.get('lok_sabha_terms', 0))

    st.markdown('---')
    st.subheader('Productivity at a Glance')

    prod = load_session_data()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=[f'LS-{int(n)}' for n in prod['lok_sabha_number']],
        y=prod['productivity_pct'],
        name='Sitting Productivity %',
        marker_color='#4A90FF',
    ))
    fig.add_trace(go.Bar(
        x=[f'LS-{int(n)}' for n in prod['lok_sabha_number']],
        y=prod['disruption_pct'],
        name='Disruption %',
        marker_color='#FF6B6B',
    ))
    fig.update_layout(
        barmode='group', template='plotly_dark',
        title='Sitting Productivity vs Disruption Rate',
        yaxis_title='Percentage', height=400,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader('Disruption Cost to Taxpayers')
    cost = load_disruption_cost()
    fig2 = px.bar(
        cost, x=[f'LS-{int(n)}' for n in cost['lok_sabha_number']],
        y='cost_crores', text='cost_crores',
        labels={'x': 'Lok Sabha', 'y': 'Cost (Rs Crores)'},
        color_discrete_sequence=['#FF6BB5'],
        template='plotly_dark',
    )
    fig2.update_traces(texttemplate='Rs %{text} Cr', textposition='outside')
    fig2.update_layout(title='Taxpayer Cost of Parliamentary Disruptions', height=400)
    st.plotly_chart(fig2, use_container_width=True)


# ─── PAGE: SESSION PRODUCTIVITY ───
elif page == 'Session Productivity':
    st.title('Session Productivity Analysis')

    prod = load_session_data()
    idx = load_productivity_index()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader('Productivity Index')
        fig = px.bar(
            idx, x=[f'LS-{int(n)}' for n in idx['lok_sabha_number']],
            y='productivity_index', text=idx['productivity_index'].round(3),
            color='productivity_index',
            color_continuous_scale='RdYlGn',
            template='plotly_dark',
        )
        fig.update_layout(title='Composite Productivity Index (0-1)', height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader('Session Type Comparison')
        stype = load_session_type()
        fig2 = px.bar(
            stype, x='session_type', y=['avg_sitting_days', 'avg_hours_lost'],
            barmode='group', template='plotly_dark',
            labels={'value': 'Days/Hours', 'variable': 'Metric'},
        )
        fig2.update_layout(title='Average Metrics by Session Type', height=400)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader('Bills Per Sitting Day')
    db = get_db()
    bpd = SessionAnalysis(db).bills_per_sitting_day()
    fig3 = px.line(
        bpd, x=[f'LS-{int(n)}' for n in bpd['lok_sabha_number']],
        y='bills_per_day', markers=True, template='plotly_dark',
        labels={'x': 'Lok Sabha', 'y': 'Bills/Day'},
    )
    fig3.update_layout(title='Legislative Efficiency: Bills Passed Per Sitting Day', height=350)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader('Key Statistics')
    db2 = get_db()
    decline = SessionAnalysis(db2).test_productivity_decline()
    st.info(
        f"Productivity trend: **{decline['trend']}** "
        f"(Spearman r={decline['correlation']}, p={decline['p_value']}) -- "
        f"{'Statistically significant' if decline['significant'] else 'Not statistically significant'}"
    )


# ─── PAGE: BILL ANALYSIS ───
elif page == 'Bill Analysis':
    st.title('Legislative Analysis')

    status = load_bill_status()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader('Bill Passage Rates')
        fig = go.Figure()
        fig.add_trace(go.Bar(x=[f'LS-{int(n)}' for n in status['lok_sabha_number']],
                             y=status['enacted'], name='Enacted', marker_color='#00D68F'))
        fig.add_trace(go.Bar(x=[f'LS-{int(n)}' for n in status['lok_sabha_number']],
                             y=status['pending'], name='Pending', marker_color='#F7C948'))
        fig.add_trace(go.Bar(x=[f'LS-{int(n)}' for n in status['lok_sabha_number']],
                             y=status['lapsed'], name='Lapsed', marker_color='#FF6B6B'))
        fig.update_layout(barmode='stack', template='plotly_dark', title='Bill Outcomes', height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader('Bill Types')
        types = load_bill_types()
        fig2 = px.pie(types, names='bill_type', values='total', template='plotly_dark',
                      title='Distribution of Bill Types', hole=0.4)
        fig2.update_layout(height=400)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader('Ministry Legislative Workload')
    ministry = load_ministry_workload()
    fig3 = px.bar(
        ministry.head(12), x='ministry', y='total_bills',
        color='enacted', template='plotly_dark',
        labels={'total_bills': 'Bills Introduced', 'enacted': 'Bills Enacted'},
    )
    fig3.update_layout(title='Top Ministries by Bills Introduced', height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader('Committee Referral Trend')
    committee = load_committee_rate()
    fig4 = px.line(
        committee, x=[f'LS-{int(n)}' for n in committee['lok_sabha_number']],
        y='referral_rate_pct', markers=True, template='plotly_dark',
    )
    fig4.update_layout(title='Bills Referred to Standing Committees (%)', height=350,
                       yaxis_title='Referral Rate %')
    st.plotly_chart(fig4, use_container_width=True)


# ─── PAGE: MP PERFORMANCE ───
elif page == 'MP Performance':
    st.title(f'MP Performance -- {selected_ls_label}')

    col1, col2 = st.columns(2)

    with col1:
        st.subheader('Gender Representation')
        gender = load_gender_data()
        gender_ls = gender[gender['lok_sabha_number'] == selected_ls]
        fig = px.pie(gender_ls, names='gender', values='mp_count',
                     template='plotly_dark', hole=0.4,
                     color_discrete_map={'Male': '#4A90FF', 'Female': '#FF6BB5'})
        fig.update_layout(title=f'Gender Split - LS {selected_ls}', height=350)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader('Gender Trend Over Time')
        gender_f = gender[gender['gender'] == 'Female']
        fig2 = px.bar(
            gender_f, x=[f'LS-{int(n)}' for n in gender_f['lok_sabha_number']],
            y='pct', text='pct', template='plotly_dark',
            color_discrete_sequence=['#FF6BB5'],
        )
        fig2.update_traces(texttemplate='%{text}%', textposition='outside')
        fig2.update_layout(title='Women MPs (%)', height=350, yaxis_title='%')
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader('Top Performing MPs')
    top = load_top_performers(selected_ls)
    st.dataframe(top[['name', 'party', 'state', 'gender', 'avg_attendance', 'total_questions', 'composite_score']],
                 use_container_width=True, hide_index=True)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader('Age Distribution')
        age = load_age_distribution(selected_ls)
        fig3 = px.bar(age, x='age_group', y='mp_count', template='plotly_dark',
                      color='avg_attendance', color_continuous_scale='RdYlGn')
        fig3.update_layout(title='MPs by Age Group (color = attendance)', height=350)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader('First Term vs Experienced')
        ft = load_first_term()
        ft_ls = ft[ft['lok_sabha_number'] == selected_ls]
        fig4 = px.bar(ft_ls, x='experience', y=['avg_attendance', 'questions_per_mp'],
                      barmode='group', template='plotly_dark')
        fig4.update_layout(title='First-term vs Experienced MPs', height=350)
        st.plotly_chart(fig4, use_container_width=True)

    st.subheader('State-wise Participation')
    state = load_state_participation(selected_ls)
    fig5 = px.scatter(
        state, x='avg_attendance', y='questions_per_mp',
        size='total_seats', color='region', hover_name='state',
        template='plotly_dark', size_max=40,
    )
    fig5.update_layout(title='State Participation (size = seats)', height=450,
                       xaxis_title='Avg Attendance %', yaxis_title='Questions per MP')
    st.plotly_chart(fig5, use_container_width=True)


# ─── PAGE: PARTY ANALYTICS ───
elif page == 'Party Analytics':
    st.title(f'Party Analytics -- {selected_ls_label}')

    overview = load_party_overview(selected_ls)
    col1, col2 = st.columns(2)

    with col1:
        st.subheader('Seats vs Attendance')
        fig = px.scatter(
            overview, x='seats', y='avg_attendance',
            size='total_questions', color='alliance',
            hover_name='party', template='plotly_dark', size_max=50,
        )
        fig.update_layout(title='Party Size vs Attendance (size = questions)', height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader('Party Attendance Ranking')
        att = load_attendance_by_party(selected_ls)
        fig2 = px.bar(
            att.head(12), x='party', y='avg_attendance',
            color='avg_attendance', color_continuous_scale='RdYlGn',
            template='plotly_dark',
        )
        fig2.update_layout(title='Average Attendance by Party', height=400)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader('Disruption Analysis')
    disruptions = load_disruption_by_party(selected_ls)
    col3, col4 = st.columns(2)

    with col3:
        fig3 = px.bar(
            disruptions, x='party', y='total_hours',
            color='cost_crores', template='plotly_dark',
            color_continuous_scale='Reds',
        )
        fig3.update_layout(title='Disruption Hours by Party', height=350)
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        fig4 = px.pie(
            disruptions, names='party', values='total_minutes',
            template='plotly_dark', hole=0.4,
        )
        fig4.update_layout(title='Share of Disruption Time', height=350)
        st.plotly_chart(fig4, use_container_width=True)

    st.subheader('Alliance Comparison Across Terms')
    alliance = load_alliance_comparison()
    fig5 = px.bar(
        alliance, x=[f'LS-{int(n)}' for n in alliance['lok_sabha_number']],
        y='avg_attendance', color='alliance', barmode='group',
        template='plotly_dark',
    )
    fig5.update_layout(title='Alliance Attendance Trend', height=400, yaxis_title='Avg Attendance %')
    st.plotly_chart(fig5, use_container_width=True)

    st.subheader('Full Party Scorecard')
    st.dataframe(overview, use_container_width=True, hide_index=True)
