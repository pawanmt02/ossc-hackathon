import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

# --- Page Configuration ---
st.set_page_config(
    page_title="ASTRA-Energy: Strategic Supply Chain Digital Twin",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Dark Command-Center Aesthetic
st.markdown("""
<style>
    .metric-card {
        background-color: #1E222D;
        border-left: 5px solid #FF4B4B;
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
    .status-alert {
        padding: 12px;
        border-radius: 6px;
        margin-bottom: 15px;
        font-weight: 500;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        background-color: #1E222D;
        border-radius: 4px;
        padding: 8px 16px;
    }
</style>
""", unsafe_allow_html=True)

# --- Static Ground-Truth Data ---
INDIA_DAILY_CONSUMPTION_MBD = 5.3  # Million barrels/day
INDIA_IMPORT_DEPENDENCY = 0.88     # 88%
SPR_BASELINE_DAYS = 9.5            # Strategic Petroleum Reserve coverage

CHOKEPOINTS = {
    "Strait of Hormuz": {"lat": 26.56, "lon": 56.25, "share": 0.42, "default_risk": 0.25},
    "Red Sea (Bab el-Mandeb)": {"lat": 12.58, "lon": 43.33, "share": 0.18, "default_risk": 0.30},
    "Suez Canal": {"lat": 30.58, "lon": 32.57, "share": 0.12, "default_risk": 0.15},
    "Strait of Malacca": {"lat": 1.43, "lon": 102.89, "share": 0.08, "default_risk": 0.05},
    "Cape of Good Hope": {"lat": -34.35, "lon": 18.47, "share": 0.05, "default_risk": 0.02}
}

SUPPLIERS = [
    {"Name": "Basrah (Iraq)", "Port": "Basra", "Lat": 30.50, "Lon": 47.81, "Via": "Strait of Hormuz", "Base_Cost": 74.5, "Lead_Time": 6, "Capacity_MBD": 1.1},
    {"Name": "Ras Tanura (Saudi Arabia)", "Port": "Ras Tanura", "Lat": 26.64, "Lon": 50.16, "Via": "Strait of Hormuz", "Base_Cost": 76.0, "Lead_Time": 5, "Capacity_MBD": 0.9},
    {"Name": "Primorsk / Urals (Russia)", "Port": "Primorsk", "Lat": 60.36, "Lon": 28.61, "Via": "Cape of Good Hope", "Base_Cost": 66.0, "Lead_Time": 28, "Capacity_MBD": 1.6},
    {"Name": "Bonny Light (Nigeria)", "Port": "Bonny", "Lat": 4.45, "Lon": 7.16, "Via": "Cape of Good Hope", "Base_Cost": 81.0, "Lead_Time": 22, "Capacity_MBD": 0.5},
    {"Name": "Corpus Christi (US Gulf)", "Port": "Corpus Christi", "Lat": 27.80, "Lon": -97.39, "Via": "Cape of Good Hope", "Base_Cost": 83.5, "Lead_Time": 38, "Capacity_MBD": 0.4},
    {"Name": "Mina Al Ahmadi (Kuwait)", "Port": "Al Ahmadi", "Lat": 29.07, "Lon": 48.14, "Via": "Strait of Hormuz", "Base_Cost": 75.2, "Lead_Time": 6, "Capacity_MBD": 0.4}
]

# --- Sidebar: Control & Disruption Modeller ---
st.sidebar.title("🛡️ ASTRA Engine Controls")
st.sidebar.markdown("**Supply Chain Resilience Operating System**")

sim_scenario = st.sidebar.selectbox(
    "Active Geopolitical Threat Scenario",
    [
        "Nominal State (Baseline Operations)",
        "Strait of Hormuz Full Blockade (45% Deficit)",
        "Red Sea Crisis & Houthi Maritime Disruption",
        "Dual Chokepoint Disruption (Hormuz + Red Sea)",
        "Custom Dynamic Shock"
    ]
)

st.sidebar.subheader("Live Stress Parameters")
if sim_scenario == "Custom Dynamic Shock":
    hormuz_risk = st.sidebar.slider("Hormuz Risk Level", 0.0, 1.0, 0.75, 0.05)
    redsea_risk = st.sidebar.slider("Red Sea Risk Level", 0.0, 1.0, 0.80, 0.05)
    brent_shock = st.sidebar.slider("Exogenous Price Spike ($/bbl)", 0.0, 40.0, 15.0, 1.0)
elif "Hormuz Full Blockade" in sim_scenario:
    hormuz_risk, redsea_risk, brent_shock = 0.98, 0.35, 28.0
elif "Red Sea Crisis" in sim_scenario:
    hormuz_risk, redsea_risk, brent_shock = 0.30, 0.92, 11.5
elif "Dual Chokepoint" in sim_scenario:
    hormuz_risk, redsea_risk, brent_shock = 0.95, 0.95, 42.0
else:
    hormuz_risk, redsea_risk, brent_shock = 0.15, 0.20, 0.0

# --- Core Simulation Engine Calculations ---
active_risks = {
    "Strait of Hormuz": hormuz_risk,
    "Red Sea (Bab el-Mandeb)": redsea_risk,
    "Suez Canal": min(redsea_risk + 0.1, 1.0),
    "Strait of Malacca": 0.08,
    "Cape of Good Hope": 0.04
}

# 1. Macro Impact Assessment
weighted_disruption = sum(CHOKEPOINTS[k]["share"] * active_risks[k] for k in CHOKEPOINTS)
daily_import_demand = INDIA_DAILY_CONSUMPTION_MBD * INDIA_IMPORT_DEPENDENCY
interrupted_volume_mbd = daily_import_demand * weighted_disruption
net_available_import = daily_import_demand - interrupted_volume_mbd
daily_spr_burn = max(0.0, daily_import_demand - net_available_import)
days_to_depletion = (SPR_BASELINE_DAYS * daily_import_demand) / (daily_spr_burn + 1e-6) if daily_spr_burn > 0 else 999.0
projected_brent = 78.50 + brent_shock + (weighted_disruption * 30.0)

# --- Header & Top Metric Stream ---
st.title("⚡ AI-Driven Energy Supply Chain Resilience Engine")
st.caption("Real-Time Geopolitical Risk Monitoring • Predictive Scenario Modeling • Dynamic Procurement Rerouting")

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Import Exposure", f"{INDIA_IMPORT_DEPENDENCY*100:.0f}%", "88% Strategic Baseline")
m2.metric("Crude At-Risk", f"{interrupted_volume_mbd:.2f} MBD", f"{weighted_disruption*100:.1f}% Choked", delta_color="inverse")
m3.metric("Projected Brent", f"${projected_brent:.2f}/bbl", f"+${projected_brent-78.50:.2f}", delta_color="inverse")
m4.metric("Strategic Reserves (SPR)", f"{min(days_to_depletion, SPR_BASELINE_DAYS):.1f} Days", f"{-daily_spr_burn:.2f} MBD Burn", delta_color="inverse")
m5.metric("System Vulnerability", f"{'CRITICAL' if weighted_disruption > 0.4 else 'ELEVATED' if weighted_disruption > 0.2 else 'SECURE'}", f"Score: {weighted_disruption*100:.0f}/100")

# --- Tabs for Agents ---
tab1, tab2, tab3, tab4 = st.tabs([
    "🌐 Supply Chain Digital Twin",
    "🤖 Geopolitical Intelligence & Risk Scoring",
    "🚢 Adaptive Procurement Orchestrator",
    "🛡️ Strategic Reserve Optimization (SPR)"
])

# ==============================================================================
# TAB 1: SUPPLY CHAIN DIGITAL TWIN
# ==============================================================================
with tab1:
    st.subheader("Geospatial Energy Transit Twin & Chokepoint Telemetry")
    
    # Destination: Jamnagar / Western Refinery Hub
    india_refinery = {"lat": 22.47, "lon": 69.07, "name": "Jamnagar / Vadinar Hub"}
    
    fig_map = go.Figure()

    # Draw Chokepoint Zones
    for cp_name, cp_data in CHOKEPOINTS.items():
        risk_val = active_risks.get(cp_name, 0.1)
        color = "red" if risk_val > 0.6 else "orange" if risk_val > 0.3 else "green"
        fig_map.add_trace(go.Scattergeo(
            lon=[cp_data["lon"]],
            lat=[cp_data["lat"]],
            mode="markers+text",
            text=[f"{cp_name}<br>Risk: {risk_val*100:.0f}%"],
            textposition="top center",
            marker=dict(size=16, color=color, symbol="octagon", line=dict(width=2, color="white")),
            name=cp_name,
            hoverinfo="text"
        ))

    # Draw Supply Lanes
    for s in SUPPLIERS:
        cp_risk = active_risks.get(s["Via"], 0.1)
        lane_color = "rgba(239, 68, 68, 0.8)" if cp_risk > 0.5 else "rgba(16, 185, 129, 0.8)"
        fig_map.add_trace(go.Scattergeo(
            lon=[s["Lon"], india_refinery["lon"]],
            lat=[s["Lat"], india_refinery["lat"]],
            mode="lines+markers",
            line=dict(width=3 if cp_risk < 0.5 else 1.5, color=lane_color, dash="dash" if cp_risk > 0.5 else "solid"),
            name=f"{s['Name']} Lane",
            hovertext=f"Supplier: {s['Name']}<br>Corridor: {s['Via']}<br>Risk Level: {cp_risk*100:.0f}%",
            hoverinfo="text"
        ))

    # Mark Destination Hub
    fig_map.add_trace(go.Scattergeo(
        lon=[india_refinery["lon"]],
        lat=[india_refinery["lat"]],
        mode="markers+text",
        text=["🇮🇳 Indian Refinery Complex"],
        textposition="bottom center",
        marker=dict(size=14, color="#3B82F6", symbol="star"),
        name="Discharge Hub"
    ))

    fig_map.update_layout(
        geo=dict(
            projection_type="natural earth",
            showland=True, landcolor="#1E222D",
            showocean=True, oceancolor="#0E1117",
            showcountries=True, countrycolor="#374151",
            center=dict(lat=20, lon=55),
            projection_scale=2.2
        ),
        margin=dict(l=0, r=0, t=20, b=0),
        height=520,
        showlegend=False
    )
    st.plotly_chart(fig_map, use_container_width=True)

# ==============================================================================
# TAB 2: GEOPOLITICAL INTELLIGENCE & SCENARIO MODELLER
# ==============================================================================
with tab2:
    st.subheader("Geopolitical NLP Ingestion & Disruption Scenario Modeller")
    
    col_nlp, col_sim = st.columns([1.2, 1.8])
    
    with col_nlp:
        st.markdown("#### 📡 Real-Time Signals Feed")
        feed_data = [
            {"Source": "AIS Maritime Tracking", "Event": f"Tanker traffic through Hormuz down by {active_risks['Strait of Hormuz']*80:.1f}%", "Impact": "CRITICAL" if hormuz_risk > 0.5 else "NOMINAL"},
            {"Source": "Geopolitical Wire", "Event": f"War risk insurance premiums surged +{(active_risks['Red Sea (Bab el-Mandeb)']*350):.0f}% for Bab el-Mandeb", "Impact": "HIGH" if redsea_risk > 0.4 else "LOW"},
            {"Source": "Satellite Intel", "Event": "VLCC congestion accumulating off Fujairah and Singapore anchorages", "Impact": "MEDIUM"}
        ]
        for item in feed_data:
            badge_color = "#DC2626" if item["Impact"] == "CRITICAL" else "#F59E0B" if item["Impact"] == "HIGH" else "#10B981"
            st.markdown(f"""
            <div style="background:#1A1D24; padding:10px; border-radius:6px; margin-bottom:8px; border-left:4px solid {badge_color};">
                <small style="color:#9CA3AF;">{item['Source']}</small><br>
                <span style="font-size:0.95em;">{item['Event']}</span>
            </div>
            """, unsafe_allow_html=True)
            
    with col_sim:
        st.markdown("#### 📉 Cascading Economic & Refining Impact Simulation")
        refining_cut_pct = min(100.0, (interrupted_volume_mbd / daily_import_demand) * 100)
        daily_gdp_loss_cr = interrupted_volume_mbd * 1800  # ₹ Crores per MBD deficit estimate
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Refinery Run Cuts", f"{refining_cut_pct:.1f}%", "-Capacity")
        c2.metric("Est. Daily GDP Drag", f"₹{daily_gdp_loss_cr:,.0f} Cr", "Industrial Slowdown")
        c3.metric("Freight Insurance Surge", f"+{weighted_disruption*240:.0f}%", "War Surcharge")
        
        # 30-Day Forward Projection Chart
        days_axis = list(range(1, 31))
        nominal_supply = [daily_import_demand] * 30
        shock_supply = [max(0.5, daily_import_demand - interrupted_volume_mbd * np.exp(-0.02 * d)) for d in days_axis]
        
        sim_fig = go.Figure()
        sim_fig.add_trace(go.Scatter(x=days_axis, y=nominal_supply, name="Target Import Demand (MBD)", line=dict(color="#10B981", dash="dot")))
        sim_fig.add_trace(go.Scatter(x=days_axis, y=shock_supply, name="Simulated Net Crude Arrival (MBD)", fill='tonexty', fillcolor='rgba(239, 68, 68, 0.2)', line=dict(color="#EF4444", width=3)))
        sim_fig.update_layout(
            title="30-Day Deficit Propagation Horizon",
            xaxis_title="Days Post Disruption Event",
            yaxis_title="Million Barrels / Day",
            template="plotly_dark",
            height=280,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(sim_fig, use_container_width=True)

# ==============================================================================
# TAB 3: ADAPTIVE PROCUREMENT ORCHESTRATOR
# ==============================================================================
with tab3:
    st.subheader("Autonomous Procurement Rerouting Matrix")
    st.markdown("Dynamic Multi-Criteria Decision Algorithm ranking alternative suppliers based on cost, transit time, and risk-adjusted delivery probability.")
    
    # Calculate Rerouting Scores
    proc_rows = []
    for s in SUPPLIERS:
        cp_risk = active_risks.get(s["Via"], 0.1)
        freight_penalty = 1.0 + (0.5 * cp_risk) if s["Via"] in ["Strait of Hormuz", "Red Sea"] else 1.0
        delivered_cost = s["Base_Cost"] * freight_penalty + (brent_shock * 0.7)
        viability_score = 100 - (cp_risk * 60) - (s["Lead_Time"] * 0.8) + (20 if s["Capacity_MBD"] >= 0.8 else 5)
        
        proc_rows.append({
            "Supplier Origin": s["Name"],
            "Transit Route": s["Via"],
            "Lead Time (Days)": s["Lead_Time"],
            "Capacity (MBD)": s["Capacity_MBD"],
            "Landed Cost ($/bbl)": round(delivered_cost, 2),
            "Corridor Risk": f"{cp_risk*100:.0f}%",
            "Procurement Score": max(5, int(viability_score)),
            "Status": "BLOCKED / CRITICAL" if cp_risk > 0.7 else "REROUTE SUGGESTED" if cp_risk > 0.4 else "RECOMMENDED ALLOCATION"
        })
    
    proc_df = pd.DataFrame(proc_rows).sort_values(by="Procurement Score", ascending=False)
    
    st.dataframe(
        proc_df.style.apply(
            lambda col: ["background-color: #064E3B" if v == "RECOMMENDED ALLOCATION" else "background-color: #7F1D1D" if v == "BLOCKED / CRITICAL" else "background-color: #78350F" for v in col],
            subset=["Status"]
        ),
        use_container_width=True,
        hide_index=True
    )
    
    st.info("💡 **Algorithmic Directive:** Increase procurement allocation from West African and Russian terminals via the Cape route to offset the deficit while initiating SPR release schedules.")

# ==============================================================================
# TAB 4: STRATEGIC RESERVE OPTIMISATION AGENT (SPR)
# ==============================================================================
with tab4:
    st.subheader("Strategic Petroleum Reserve (SPR) Dynamic Drawdown & Refill Scheduler")
    
    spr_col1, spr_col2 = st.columns([1, 2])
    
    with spr_col1:
        st.markdown("#### SPR Depletion Controls")
        current_spr_stock_mb = SPR_BASELINE_DAYS * daily_import_demand
        st.metric("Total SPR Reserve Stock", f"{current_spr_stock_mb:.1f} M Barrels")
        st.metric("Daily Drawdown Rate Required", f"{daily_spr_burn:.2f} MBD")
        st.metric("Critical Buffer Threshold", "3.0 Days (Emergency Fleet Only)")
        
    with spr_col2:
        spr_timeline = list(range(0, 25))
        spr_levels = []
        stock = current_spr_stock_mb
        for d in spr_timeline:
            spr_levels.append(max(0.0, stock / daily_import_demand))
            stock -= daily_spr_burn
            
        fig_spr = go.Figure()
        fig_spr.add_trace(go.Scatter(x=spr_timeline, y=spr_levels, mode='lines+markers', name="Available SPR Days", line=dict(color="#F59E0B", width=3)))
        fig_spr.add_hline(y=3.0, line_dash="dash", line_color="red", annotation_text="Critical Red Line (3.0 Days)")
        fig_spr.update_layout(
            title="SPR Runway Trajectory under Unmitigated Disruption",
            xaxis_title="Days from Inception",
            yaxis_title="Reserve Cover (Days of National Consumption)",
            template="plotly_dark",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig_spr, use_container_width=True)