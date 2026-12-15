import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk

from data import load_data
from analytics import run_scenarios, district_times, two_sfca, classify_action

st.set_page_config(page_title="EduAccess | Spatial education intelligence",
                   page_icon="🌍", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #F5F7FB; }
.block-container { padding-top: 1.4rem; max-width: 1500px; }
h1,h2,h3 { font-family: 'Manrope', sans-serif; color:#12233F; letter-spacing:-.035em; }
.hero { background:linear-gradient(115deg,#101D35 0%,#193B62 62%,#28618A 100%);
padding:34px 38px;border-radius:22px;color:white;margin-bottom:20px; }
.hero h1 { color:white;font-size:42px;line-height:1.08;margin:8px 0 12px; }
.hero p { color:#D3E1F0;font-size:16px;max-width:720px; }
.eyebrow { text-transform:uppercase;letter-spacing:.16em;font-size:11px;font-weight:700;color:#8CC7FF; }
.metric { background:white;border:1px solid #E7ECF3;border-radius:16px;padding:18px 20px;min-height:112px; }
.metric-label { color:#68778D;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.08em; }
.metric-value { color:#132A49;font-family:Manrope;font-size:29px;font-weight:800;margin-top:6px; }
.metric-note { color:#8491A3;font-size:12px;margin-top:2px; }
.section-kicker { color:#3877A8;font-weight:700;text-transform:uppercase;letter-spacing:.12em;font-size:11px; }
div[data-testid="stSidebar"] { background:#101D35; }
div[data-testid="stSidebar"] * { color:#EDF4FC !important; }
div[data-testid="stSidebar"] .stSelectbox div { color:#14243B !important; }
div[data-testid="stSidebar"] .stSlider label { color:#EDF4FC !important; }
div[data-testid="stTabs"] button { font-weight:700; }
div[data-testid="stAlert"] { border-radius:12px; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

districts, schools, amenities = load_data()

st.sidebar.markdown("## 🌍 EduAccess")
st.sidebar.caption("SPATIAL EDUCATION INTELLIGENCE")
st.sidebar.markdown("---")
st.sidebar.markdown("### Model controls")
walk = st.sidebar.slider("Walking threshold (km)", 0.2, 2.0, 0.8, 0.1)
speed = st.sidebar.slider("Assumed bus speed (km/h)", 8, 35, 18, 1)
school_weight = st.sidebar.slider("School weight in composite index", 0.0, 1.0, 0.8, 0.05)
st.sidebar.caption("Amenity weight is 1 − school weight.")
amenity_weight = 1.0 - school_weight
st.sidebar.markdown("---")
st.sidebar.caption("TARAZ, KAZAKHSTAN · PROTOTYPE 0.1")

times = district_times(districts, schools, amenities, walk, speed)
times["composite_min"] = school_weight*times.strong_school_min + amenity_weight*times.amenity_min
access, gini = two_sfca(districts, schools, walk, speed)
times["school_access_2sfca"] = access
times["action_flag"] = times.apply(classify_action, axis=1)
scenarios, _ = run_scenarios(districts, schools, amenities)
center = times[~times.is_periphery]
periphery = times[times.is_periphery]
center_avg = (center.composite_min*center.children).sum()/center.children.sum()
periphery_avg = (periphery.composite_min*periphery.children).sum()/periphery.children.sum()
ratio = periphery_avg/center_avg if center_avg else 0

st.markdown("""
<div class="hero">
  <div class="eyebrow">CivicTech · EdTech · Spatial analytics</div>
  <h1>Every child deserves<br>access to opportunity.</h1>
  <p>EduAccess helps cities understand educational accessibility, identify spatial gaps,
  and explore evidence-informed infrastructure scenarios.</p>
  <div style="font-size:12px;color:#AFC7DF;margin-top:18px">TARAZ, KAZAKHSTAN &nbsp; / &nbsp; RESEARCH PROTOTYPE</div>
</div>
""", unsafe_allow_html=True)

st.warning("Research prototype: supplied district, school and amenity inputs are unverified. Travel times use a straight-line distance multiplier, not routed street-network journeys. Do not use these outputs for official decisions.")

m1,m2,m3,m4 = st.columns(4)
metrics = [
    ("DISTRICT AREAS",f"{len(districts)}","User-provided study zones"),
    ("SCHOOLS",f"{len(schools)}","Unverified seed inventory"),
    ("CHILD POPULATION",f"{districts.children.sum():,.0f}","Estimated from supplied assumptions"),
    ("SCHOOL ACCESS GINI",f"{gini:.3f}" if pd.notna(gini) else "N/A","Relative 2SFCA distribution"),
]
for col,(label,value,note) in zip([m1,m2,m3,m4],metrics):
    col.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)

st.write("")
tab_overview, tab_map, tab_inequality, tab_scenarios, tab_method = st.tabs(
    ["Overview","Interactive map","Inequality analysis","Scenario lab","Methodology & data"]
)

with tab_overview:
    st.markdown('<div class="section-kicker">01 / City snapshot</div>',unsafe_allow_html=True)
    left,right = st.columns([1.25,1])
    with left:
        chart = times.sort_values("composite_min",ascending=True)
        fig = px.bar(chart,x="composite_min",y="district",orientation="h",
                     color="is_periphery",color_discrete_map={True:"#E49A55",False:"#397EAD"},
                     labels={"composite_min":"Weighted access time (minutes)","district":"","is_periphery":"Peripheral zone"},
                     title="Estimated composite access time by study area")
        fig.update_layout(template="plotly_white",height=520,margin=dict(l=10,r=10,t=55,b=10),
                          legend_title_text="",font_family="DM Sans")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.markdown("#### Center vs. periphery")
        st.metric("Weighted composite time · center",f"{center_avg:.1f} min")
        st.metric("Weighted composite time · periphery",f"{periphery_avg:.1f} min",
                  delta=f"{(ratio-1)*100:+.1f}% vs. center",delta_color="inverse")
        st.metric("Periphery / center ratio",f"{ratio:.2f}×")
        st.caption("Composite time combines nearest strong-school and nearest amenity time using the selected weights. It is a screening indicator, not a validated accessibility standard.")
    st.markdown("#### Priority screening")
    priority = times.sort_values("composite_min",ascending=False).merge(
        districts[["district","pop_k","child_share"]],on="district",how="left")
    st.dataframe(priority[["district","children","strong_school_min","any_school_min","amenity_min","composite_min","action_flag"]]
                 .rename(columns={"district":"Study area","children":"Estimated children","strong_school_min":"Strong-school min","any_school_min":"Any-school min","amenity_min":"Amenity min","composite_min":"Composite min","action_flag":"Screening flag"}),
                 use_container_width=True,hide_index=True)

with tab_map:
    st.markdown('<div class="section-kicker">02 / Spatial explorer</div>',unsafe_allow_html=True)
    layer = st.radio("Map layer",["Study areas","Schools","Amenities"],horizontal=True)
    if layer == "Study areas":
        mapdf = times.merge(districts[["district","lat","lon"]],on="district")
        mapdf["size"] = 90 + mapdf.composite_min*10
        mapdf["color"] = mapdf.is_periphery.map(lambda x:[222,145,76,190] if x else [51,126,173,190])
        tooltip = {"html":"<b>{district}</b><br/>Composite: {composite_min} min<br/>Children: {children}","style":{"backgroundColor":"#14243B","color":"white"}}
        layer_obj = pdk.Layer("ScatterplotLayer",data=mapdf,get_position="[lon, lat]",
                              get_radius="size",get_fill_color="color",pickable=True,opacity=.82)
    elif layer == "Schools":
        mapdf=schools.copy()
        mapdf["color"]=mapdf.tier.map({"top":[30,160,120,220],"strong":[60,130,200,220],"regular":[150,160,175,220]})
        mapdf["size"]=150
        tooltip={"html":"<b>{name}</b><br/>Tier: {tier}<br/>Capacity (unverified): {capacity}","style":{"backgroundColor":"#14243B","color":"white"}}
        layer_obj=pdk.Layer("ScatterplotLayer",data=mapdf,get_position="[lon, lat]",get_radius="size",
                            get_fill_color="color",pickable=True,opacity=.9)
    else:
        mapdf=amenities.copy()
        mapdf["color"]=[[190,125,220,220]]*len(mapdf); mapdf["size"]=170
        tooltip={"html":"<b>{name}</b><br/>Type: {type}","style":{"backgroundColor":"#14243B","color":"white"}}
        layer_obj=pdk.Layer("ScatterplotLayer",data=mapdf,get_position="[lon, lat]",get_radius="size",
                            get_fill_color="color",pickable=True,opacity=.9)
    view=pdk.ViewState(latitude=42.895,longitude=71.365,zoom=11.5,pitch=0)
    st.pydeck_chart(pdk.Deck(layers=[layer_obj],initial_view_state=view,tooltip=tooltip,
                             map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"),
                    use_container_width=True)
    st.caption("Points represent supplied coordinates, not official district boundaries. The map is a point-based prototype, not a choropleth GIS map.")

with tab_inequality:
    st.markdown('<div class="section-kicker">03 / Distribution & inequality</div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1:
        fig=px.bar(times.sort_values("school_access_2sfca"),x="school_access_2sfca",y="district",
                   orientation="h",color="is_periphery",
                   color_discrete_map={True:"#E49A55",False:"#397EAD"},
                   labels={"school_access_2sfca":"Relative 2SFCA score","district":"","is_periphery":"Peripheral"})
        fig.update_layout(template="plotly_white",height=520,title="Relative school accessibility (2SFCA)")
        st.plotly_chart(fig,use_container_width=True)
    with c2:
        sorted_df=times.sort_values("school_access_2sfca").copy()
        w=sorted_df.children.to_numpy()
        x=sorted_df.school_access_2sfca.to_numpy()
        total=(w*x).sum()
        if total>0:
            xp=[0]+list((w.cumsum()/w.sum()))
            yp=[0]+list(((w*x).cumsum()/total))
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=xp,y=yp,mode="lines+markers",name="Accessibility distribution",
                                     line=dict(color="#2878A8",width=3),fill="tozeroy"))
            fig.add_trace(go.Scatter(x=[0,1],y=[0,1],mode="lines",name="Equality benchmark",
                                     line=dict(color="#AAB5C4",dash="dash")))
            fig.update_layout(title=f"Weighted Lorenz curve · Gini {gini:.3f}",
                              xaxis_title="Cumulative share of children",
                              yaxis_title="Cumulative share of 2SFCA accessibility",
                              template="plotly_white",height=520)
            st.plotly_chart(fig,use_container_width=True)
        else:
            st.info("Lorenz curve unavailable because total accessibility is zero.")
    st.info("A low Gini does not necessarily mean good access: every area could have similarly poor access. Always interpret inequality together with absolute accessibility.")

with tab_scenarios:
    st.markdown('<div class="section-kicker">04 / Scenario lab</div>',unsafe_allow_html=True)
    st.markdown("#### Sensitivity scenarios")
    st.dataframe(scenarios.round(3),use_container_width=True,hide_index=True)
    fig=px.bar(scenarios,x="code",y=["center_weighted_min","periphery_weighted_min"],barmode="group",
               labels={"value":"Weighted composite minutes","code":"Scenario","variable":"Area"},
               title="Center and periphery under alternative assumptions",
               color_discrete_sequence=["#397EAD","#E49A55"])
    fig.update_layout(template="plotly_white",height=420)
    st.plotly_chart(fig,use_container_width=True)
    st.markdown("#### Intervention concept")
    intervention=st.selectbox("Choose an intervention",["New school","School bus route","New learning / library center"])
    st.caption("This prototype does not yet calculate the effect or cost of a proposed facility or route. The next engineering milestone is to add user-selected locations, capacities, costs and network rerouting, then recompute the model.")
    st.write(f"Selected intervention: **{intervention}**")
    st.warning("Do not interpret the scenario sensitivity table as the effect of constructing infrastructure. S5/S6 change the composite-index weights; the school-only 2SFCA Gini is expected to remain unchanged.")

with tab_method:
    st.markdown('<div class="section-kicker">05 / Transparency & reproducibility</div>',unsafe_allow_html=True)
    st.markdown("### Model specification")
    st.latex(r"A_i = \\sum_j R_j W(t_{ij})")
    st.latex(r"R_j = \\frac{S_j}{\\sum_k P_k W(t_{kj})}")
    st.markdown("The current prototype uses a Gaussian distance-decay function and a two-step floating catchment area (2SFCA) structure. The reported accessibility score is relative and depends on the chosen catchment, decay function, capacity definition and data coverage.")
    st.markdown("### Data quality register")
    quality=pd.DataFrame([
        ["Study-area centroids","User-provided coordinates","Unverified","Replace with official polygons / validated centroids"],
        ["School coordinates","User-provided coordinates","Unverified","Verify each school against authoritative sources"],
        ["School capacity","User-provided values","Unverified","Obtain enrolment and usable capacity, avoid double-counting"],
        ["Child population","Population × assumed child share","Estimated","Use official small-area age-specific population"],
        ["Road network","Not implemented","Missing","Use validated pedestrian and transit networks"],
        ["Bus speeds / waiting","Scenario assumptions","Assumed","Calibrate with schedules, GPS or field observations"],
        ["School quality tiers","User-provided categories","Unverified","Define transparent, defensible quality measures"],
        ["Amenities inventory","Four supplied points","Incomplete","Build a complete verified inventory"],
    ],columns=["Dataset","Current representation","Status","Required action"])
    st.dataframe(quality,use_container_width=True,hide_index=True)
    st.markdown("### Limitations")
    st.markdown("""
    - Study areas are represented by single points, not polygons.
    - Travel time is approximated from straight-line distance with a fixed road factor.
    - Transit schedules, transfers, barriers, safety and school catchment rules are not modeled.
    - School tier multipliers are illustrative and require validation.
    - Capacity is not necessarily equivalent to available seats.
    - Results describe modeled spatial access, not admission probability or educational outcomes.
    """)
    st.markdown("### Export")
    csv=times.to_csv(index=False).encode("utf-8-sig")
    st.download_button("Download district analysis (CSV)",csv,"eduaccess_taraz_districts.csv","text/csv")
    scen_csv=scenarios.to_csv(index=False).encode("utf-8-sig")
    st.download_button("Download sensitivity scenarios (CSV)",scen_csv,"eduaccess_scenarios.csv","text/csv")

st.markdown("---")
st.caption("EDUACCESS · Research prototype · Taraz, Kazakhstan · Outputs are exploratory and must be independently validated before policy use.")
