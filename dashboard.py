"""
dashboard.py
------------
Streamlit app — KPI cards, charts, statistical output panels.

Visualises all simulation metrics in real time, allowing transparent
inspection by technical and non-technical stakeholders.
Compatible with EAUC and People & Planet sustainability reporting templates.

Run with:
  streamlit run dashboard.py
"""

import os
import json
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

st.set_page_config(
    page_title='Smart Parking ABM — Keele University',
    page_icon='🅿️',
    layout='wide',
)

SUMMARY_PATH = os.path.join('data', 'results', 'summary.json')
CSV_PATH     = os.path.join('data', 'results', 'simulation_results.csv')


@st.cache_data
def load_data():
    if not os.path.exists(SUMMARY_PATH) or not os.path.exists(CSV_PATH):
        return None, None
    with open(SUMMARY_PATH) as f:
        summary = json.load(f)
    df = pd.read_csv(CSV_PATH)
    return summary, df


# ── Title ─────────────────────────────────────────────────────────────────────
st.title('🅿️  Intelligent Car Parking Management — Keele University Campus')
st.caption('COM748 MSc Research Project  ·  Ulster University  ·  Umer Javed (B01037917)  ·  Supervisor: Nasir Iqbal')
st.divider()

summary, df = load_data()

if summary is None:
    st.warning('No results found. Run `python evaluate.py` first, then refresh.')
    st.stop()

fcfs  = summary['fcfs']
agent = summary['agent']
ttest = summary['paired_t_test']

reduction = (fcfs['search_time_mean_s'] - agent['search_time_mean_s']) \
            / fcfs['search_time_mean_s'] * 100
util_gain = agent['utilisation_mean_pct'] - fcfs['utilisation_mean_pct']

# ── KPI Cards ─────────────────────────────────────────────────────────────────
st.subheader('Key Performance Indicators')
c1, c2, c3, c4, c5 = st.columns(5)

c1.metric('FCFS Avg Search Time',
          f"{fcfs['search_time_mean_s']:.0f} s",
          delta=f"std = {fcfs['search_time_std_s']} s")

c2.metric('Agent-Based Search Time',
          f"{agent['search_time_mean_s']:.0f} s",
          delta=f"↓ {reduction:.1f}% vs FCFS")

c3.metric('Space Utilisation',
          f"{agent['utilisation_mean_pct']:.0f}%",
          delta=f"+{util_gain:.0f} pp vs FCFS ({fcfs['utilisation_mean_pct']:.0f}%)")

c4.metric('Est. CO₂ Saving',
          f"≈ {agent['co2_saving_kg_per_day']:.0f} kg/day",
          delta=f"≈ {agent['co2_saving_annual_t']} t/year")

sig_label = '✓ p < 0.05 — Significant' if ttest['significant'] else '✗ Not significant'
c5.metric('Paired t-test',
          f"p = {ttest['p_value']:.4f}",
          delta=sig_label)

st.divider()

# ── Fig 3: Search time distribution ──────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader('Fig 3 — Search Time Distribution (30 Runs)')
    fig3 = go.Figure()
    fig3.add_trace(go.Box(
        y=df['fcfs_search_time_s'], name='FCFS Baseline',
        marker_color='#EF4444', boxmean='sd',
        line=dict(color='#DC2626'),
    ))
    fig3.add_trace(go.Box(
        y=df['agent_search_time_s'], name='Agent-Based System',
        marker_color='#3B82F6', boxmean='sd',
        line=dict(color='#2563EB'),
    ))
    fig3.update_layout(
        yaxis_title='Search Time (seconds)',
        height=400,
        annotations=[dict(
            text=f"p = {ttest['p_value']:.4f} (paired t-test, N=30)",
            xref='paper', yref='paper', x=0.5, y=1.02,
            showarrow=False, font=dict(size=11, color='#1e40af'),
        )]
    )
    st.plotly_chart(fig3, use_container_width=True)

# ── Fig 4: Headline metrics comparison ───────────────────────────────────────
with col_right:
    st.subheader('Fig 4 — Headline Metrics Comparison')
    fig4 = make_subplots(
        rows=1, cols=2,
        subplot_titles=('(a) Avg Search Time (s)', '(b) Space Utilisation (%)'),
    )
    for col_idx, (fv, av, label) in enumerate([
        (fcfs['search_time_mean_s'],   agent['search_time_mean_s'],   'Search Time'),
        (fcfs['utilisation_mean_pct'], agent['utilisation_mean_pct'], 'Utilisation'),
    ], start=1):
        fig4.add_trace(go.Bar(
            name='FCFS Baseline', x=['FCFS'], y=[fv],
            marker_color='#EF4444', showlegend=(col_idx == 1),
        ), row=1, col=col_idx)
        fig4.add_trace(go.Bar(
            name='Agent-Based', x=['Agent'], y=[av],
            marker_color='#3B82F6', showlegend=(col_idx == 1),
        ), row=1, col=col_idx)
    fig4.update_layout(height=400, barmode='group')
    st.plotly_chart(fig4, use_container_width=True)

# ── Fig 5: Utilisation by replication ────────────────────────────────────────
st.subheader('Fig 5 — Space Utilisation Across 30 Simulation Runs')
fig5 = go.Figure()
fig5.add_trace(go.Scatter(
    x=df['replication'], y=df['fcfs_utilisation_pct'],
    mode='lines+markers', name='FCFS Baseline',
    line=dict(color='#EF4444'), marker=dict(size=5),
))
fig5.add_trace(go.Scatter(
    x=df['replication'], y=df['agent_utilisation_pct'],
    mode='lines+markers', name='Agent-Based System',
    line=dict(color='#3B82F6'), marker=dict(size=5),
))
fig5.update_layout(
    xaxis_title='Replication', yaxis_title='Space Utilisation (%)',
    height=320, yaxis=dict(range=[0, 100]),
)
st.plotly_chart(fig5, use_container_width=True)

# ── Statistical Output Panel ──────────────────────────────────────────────────
st.subheader('Statistical Output Panel')
col1, col2 = st.columns(2)

with col1:
    st.markdown('**Paired t-test Results**')
    st.markdown(f"""
| Parameter | Value |
|---|---|
| Test | Paired t-test (scipy.stats.ttest_rel) |
| N replications | {summary['n_replications']} |
| t-statistic | {ttest['t_statistic']} |
| p-value | {ttest['p_value']} |
| α level | {ttest['alpha']} |
| Significant | {'Yes ✓' if ttest['significant'] else 'No ✗'} |
| Seed pattern | run × 42 |
    """)

with col2:
    st.markdown('**TABLE I — Simulation Results**')
    st.markdown(f"""
| Metric | FCFS | Agent-Based |
|---|---|---|
| Avg Search Time (s) | {fcfs['search_time_mean_s']} | {agent['search_time_mean_s']} |
| Std Dev (s) | {fcfs['search_time_std_s']} | {agent['search_time_std_s']} |
| Space Utilisation (%) | {fcfs['utilisation_mean_pct']} | {agent['utilisation_mean_pct']} |
| Est. CO₂ (kg/day) | — | {agent['co2_saving_kg_per_day']} |
| Est. CO₂ (t/year) | — | {agent['co2_saving_annual_t']} |
    """)

# ── Methodology ───────────────────────────────────────────────────────────────
with st.expander('CO₂ Estimation Methodology (EPA Method)'):
    st.markdown("""
**Calculation follows Al-Khafajiy et al. (2020):**

1. Time saved per vehicle = FCFS mean − Agent mean
2. Distance saved = time saved × 15 km/h cruising speed × 1,000 vehicles/day
3. Fuel saved = distance / 25 mpg
4. CO₂ saved = fuel × **8.89 kg/gallon** (EPA conversion factor)
5. Annual = daily × 150 academic weekdays (30-week Keele year)

*Conservative lower bound — excludes idling emissions, brake/tyre particulates,
and lifecycle infrastructure carbon (Biswas et al. 2022).*

**Aligned with:** EAUC Sustainability Leadership Scorecard and People & Planet
University League reporting templates (Scope 1 transport emissions).
    """)
