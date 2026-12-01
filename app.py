import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='China +1 | Investment Intelligence', layout='wide')
D=json.loads((Path(__file__).parent/'data.json').read_text())
c=pd.DataFrame(D['countries']).rename(columns={'name':'Country','risk_avg_0_100':'Risk score','risk':'Risk (1–10)','opp':'Opportunity','final_alloc':'Allocation ($M)','final_weight':'Weight (%)','group':'Role','quadrant':'Quadrant','cluster':'Cluster'})
c['Cluster']=c['Cluster'].astype(str)
base=next(x for x in D['strategies'] if x['Portfolio']=='C - Original Constrained')
colors=['#0D9488','#D97706','#35577D','#94A3B8']
def chart(fig):
    fig.update_layout(template='plotly_white',margin=dict(l=15,r=20,t=30,b=15),font=dict(color='#182638'),colorway=colors)
    st.plotly_chart(fig,use_container_width=True)
def table(df):
    st.dataframe(df.round(3),hide_index=True,use_container_width=True)
def bars(df,x,y,color=None):
    ordered=df.sort_values(x,ascending=False)
    palette={'1':colors[0],'2':colors[1],'Cluster 1':colors[0],'Cluster 2':colors[1],'Diversification destination':colors[0],'Established hub':colors[1]}
    fig=px.bar(ordered,x=x,y=y,color=color,orientation='h',text=x,
               color_discrete_sequence=colors,color_discrete_map=palette)
    fig.update_yaxes(categoryorder='array',categoryarray=ordered[y].tolist(),autorange='reversed',title=None)
    fig.update_traces(texttemplate='%{x:.2f}',textposition='outside',cliponaxis=False)
    fig.update_xaxes(range=[0,float(ordered[x].max())*1.18])
    fig.update_layout(height=max(340,38*len(ordered)),legend_title_text=color or '')
    return fig
def metrics(items):
    for col,(label,value) in zip(st.columns(len(items)),items):
        with col.container(border=True):
            st.metric(label,value)
st.sidebar.title('CHINA +1')
st.sidebar.caption('NYU • Foundations of Business Analytics')
page=st.sidebar.radio('Navigate',['Executive Overview','Country Risk','Risk & Opportunity','Capital Allocation','Sensitivity Analysis','Investment Simulator','Methodology'])
st.sidebar.divider()
st.sidebar.caption('Risk data: 2020–2025 | Opportunity: 2021–2023 / LPI 2022 survey. Offline academic model; no live data.')
st.title(page)
st.caption('$300M family office • China +1 supply-chain diversification • Proposed 2027–2029 strategy')
if page=='Executive Overview':
    metrics([('Capital','$300M'),('Countries','13'),('Risk indicators','8'),('K-Means clusters','2')])
    metrics([('Diversification destinations',f"{base['Beneficiary_Exposure_Percent']:.1f}%"),('Priority countries',f"{base['Priority_Exposure_Percent']:.0f}%"),('China exposure',f"{base['China_Exposure_Percent']:.0f}%"),('Constraints',base['Constraint_Compliance'])])
    a,b=st.columns([1.4,1])
    with a:
        st.subheader('Explore the investment landscape')
        measure=st.radio('Compare by',['Allocation ($M)','Risk score','Opportunity'],horizontal=True)
        roles=st.multiselect('Country groups',sorted(c.Role.unique()),default=sorted(c.Role.unique()))
        subset=c[c.Role.isin(roles)]
        if subset.empty: st.warning('Select at least one country group.')
        else: chart(bars(subset,measure,'Country','Role'))
    with b:
        st.subheader('Strategic priorities')
        for r in D['exec_recs'][:4]:
            with st.container(border=True):
                st.markdown('**'+r['Strategic_Priority']+' — '+r['Target_Countries']+'**')
                st.write(r['Executive_Recommendation'])
    st.info('Proposed allocation, conditional on due diligence. Model scores are not return forecasts.')
elif page=='Country Risk':
    st.subheader('Country risk rankings | 2023–2025 average')
    st.caption('0–100 relative risk score; higher means greater risk. Rank 1 is lowest risk.')
    low=c.loc[c['Risk score'].idxmin()]; high=c.loc[c['Risk score'].idxmax()]
    metrics([('Lowest relative risk',low.Country),('Lowest score',f"{low['Risk score']:.2f}"),('Highest relative risk',high.Country),('Highest score',f"{high['Risk score']:.2f}")])
    ranked=c.assign(Cluster='Cluster '+c.Cluster)
    fig=bars(ranked,'Risk score','Country','Cluster')
    fig.update_xaxes(range=[0,100])
    chart(fig)
    st.caption('Bars are sorted by score, not cluster. Cluster membership describes indicator profiles, not strict risk tiers.')
    st.subheader('Historical risk trends')
    p=pd.DataFrame(D['panel']); chosen=st.multiselect('Countries to compare',sorted(c.Country),default=['China','Vietnam','South Korea','Turkey'])
    chart(px.line(p[p.country.isin(chosen)].sort_values('year'),x='year',y='score',color='country',markers=True,labels={'score':'Risk score (0–100)','year':'Year'}))
    st.subheader('Compare country profiles')
    pair=st.multiselect('Select up to four countries',sorted(c.Country),default=['India','Vietnam'],max_selections=4,key='profile_compare')
    if pair:
        profiles=pd.DataFrame([dict(Country=r['country'],**dict(zip(D['risk_vars'],r['norm']))) for r in D['panel'] if r['year']>=2023]).groupby('Country').mean().reset_index()
        long=profiles[profiles.Country.isin(pair)].melt(id_vars='Country',var_name='Indicator',value_name='Normalized risk')
        chart(px.bar(long,x='Indicator',y='Normalized risk',color='Country',barmode='group',range_y=[0,100]))
    st.subheader('K-Means clustering')
    a,b=st.columns(2)
    with a:
        k=pd.DataFrame(D['kmeans']['summary']);k['cluster']=k.cluster.astype(str)
        chart(px.bar(k,x='cluster',y='avg',color='cluster',text='countries',labels={'avg':'Average risk','cluster':'Cluster','countries':'Country count'}))
    with b:
        table(c[['Country','Cluster','Risk score']].sort_values(['Cluster','Risk score']))
    st.caption(D['kmeans']['note'])
    with st.expander('Indicator profile by country'):
        prof=pd.DataFrame([dict(country=r['country'],**dict(zip(D['risk_vars'],r['norm']))) for r in D['panel'] if r['year']>=2023]).groupby('country').mean()
        chart(px.imshow(prof,aspect='auto',zmin=0,zmax=100,color_continuous_scale='YlOrRd',labels={'color':'Risk'}))
elif page=='Risk & Opportunity':
    st.info('Allocation risk (1–10) = 1 + 9 × country risk score (0–100) / 100. Opportunity is a separate index; higher opportunity is better.')
    st.caption('Opportunity is separate from risk: FDI 40%, manufactured exports 35%, logistics performance 25%.')
    a,b=st.columns([1,1.4])
    with a:
        st.subheader('Opportunity ranking (1–10)');chart(bars(c,'Opportunity','Country'))
    with b:
        st.subheader('Risk–opportunity matrix')
        fig=px.scatter(c,x='Risk (1–10)',y='Opportunity',color='Quadrant',size='Allocation ($M)',hover_name='Country',text='Country',size_max=32,color_discrete_sequence=colors)
        fig.update_traces(textposition='top center',textfont_size=11);fig.update_layout(height=510,legend=dict(orientation='h',y=-0.2));chart(fig)
    st.caption('Quadrant classifications are imported from the team model; bubble size represents proposed capital.')
    country=st.selectbox('Explore a country',sorted(c.Country));r=c[c.Country==country].iloc[0]
    metrics([('Risk (1–10)',f"{r['Risk (1–10)']:.2f}"),('Opportunity',f"{r.Opportunity:.2f}"),('Allocation',f"${r['Allocation ($M)']:.2f}M")])
    st.write('**Investment rationale:** '+r.rationale);st.write('**Target industries:** '+r.target_industries);st.write('**Risk mitigation:** '+r.mitigation)
elif page=='Capital Allocation':
    st.caption('Strategy C — original constrained allocation. All 13 countries funded; model constraints satisfied.')
    metrics([('Total',f"${c['Allocation ($M)'].sum():.0f}M"),('Weighted risk (1–10)',f"{base['Weighted_Risk']:.2f}"),('Weighted opportunity',f"{base['Weighted_Opportunity']:.2f}"),('Largest country',f"{base['Maximum_Country_Weight_Percent']:.2f}%")])
    a,b=st.columns(2)
    with a:
        st.subheader('Final vs equal-weight benchmark')
        q=c[['Country','Allocation ($M)']].copy();q['Equal weight']=q.Country.map(lambda n:D['strategy_alloc'][n]['A - Equal Weight']);q=q.rename(columns={'Allocation ($M)':'Final'})
        chart(px.bar(q.sort_values('Final'),x=['Final','Equal weight'],y='Country',orientation='h',barmode='group',labels={'value':'USD millions','variable':'Strategy'},color_discrete_sequence=colors))
    with b:
        st.subheader('Proposed industry exposure')
        ind=pd.DataFrame(D['industries']);fig=bars(ind,'Allocation_Millions','Broad_Industry');fig.update_xaxes(title='USD millions');fig.update_traces(texttemplate='$%{x:.2f}M');chart(fig)
        st.caption('Analyst-defined industry groups; company diligence pending. Rounded source allocations total $300.0001M.')
    st.subheader('Interactive portfolio comparison')
    strategies=pd.DataFrame(D['strategies'])
    selected=st.selectbox('Explore an existing modeled portfolio',strategies.Portfolio.tolist(),index=strategies.Portfolio.tolist().index('C - Original Constrained'))
    sr=strategies[strategies.Portfolio==selected].iloc[0]
    metrics([('Weighted risk',f'{sr.Weighted_Risk:.2f}'),('Weighted opportunity',f'{sr.Weighted_Opportunity:.2f}'),('China exposure',f'{sr.China_Exposure_Percent:.2f}%'),('Constraints',sr.Constraint_Compliance)])
    alloc=c[['Country','Allocation ($M)']].copy()
    alloc['Selected strategy ($M)']=alloc.Country.map(lambda n:D['strategy_alloc'][n][selected])
    alloc['Difference ($M)']=alloc['Selected strategy ($M)']-alloc['Allocation ($M)']
    comparison=alloc.rename(columns={'Allocation ($M)':'Original portfolio','Selected strategy ($M)':'Selected strategy'})
    st.markdown('**Actual capital allocation comparison**')
    chart(px.bar(comparison.sort_values('Original portfolio'),x=['Original portfolio','Selected strategy'],y='Country',orientation='h',barmode='group',labels={'value':'Allocation ($M)','variable':'Portfolio'},color_discrete_sequence=colors))
    if alloc['Difference ($M)'].abs().le(0.000001).all():
        st.info('No change in capital allocation compared to the original portfolio.')
    else:
        st.markdown('**Change from original portfolio**')
        changes=alloc.sort_values('Difference ($M)').copy()
        changes['Change']=changes['Difference ($M)'].apply(lambda x:'Increase' if x>0 else ('Decrease' if x<0 else 'No change'))
        fig=px.bar(changes,x='Difference ($M)',y='Country',orientation='h',color='Change',color_discrete_map={'Increase':colors[0],'Decrease':colors[1],'No change':'#94A3B8'})
        fig.add_vline(x=0,line_color='#94A3B8')
        chart(fig)
    table(alloc)
    st.caption('Difference versus the official constrained portfolio. These are precomputed team scenarios, not a new optimization.')
    st.subheader('Country allocations and rationale')
    q=c[['Country','Allocation ($M)','Weight (%)','Quadrant','rationale']].sort_values('Allocation ($M)',ascending=False);table(q)
    st.download_button('Download allocation CSV',q.to_csv(index=False),'allocation.csv','text/csv')
    st.subheader('Constraint compliance')
    table(pd.DataFrame(D['constraint_audit'])[['Constraint','Rule','Limit_Percent','Final_Percent','Final_Status']])
    with st.expander('Compare portfolio strategies'):
        table(pd.DataFrame(D['strategies'])[['Portfolio','Weighted_Risk','Weighted_Opportunity','HHI','Constraint_Compliance']])
elif page=='Sensitivity Analysis':
    st.subheader('Risk ranking sensitivity')
    sm=pd.DataFrame(D['risk_sensitivity']['metrics']).set_index('metric')
    corr=sm.loc['Rank Correlation']; change=sm.loc['Maximum Rank Change']; unchanged=sm.loc['Countries with Unchanged Rank']
    metrics([('Equal-weight correlation',f"{corr['equal']:.3f}"),('Governance correlation',f"{corr['gov']:.3f}"),('Maximum rank change',str(int(change.max()))),('Unchanged in each test',f"{int(unchanged['equal'])}/{len(c)}")])
    st.info('Rankings remain relatively stable under the two tested weighting scenarios; this does not establish robustness to all assumptions.')
    q=pd.DataFrame(D['risk_sensitivity']['rows']).rename(columns={'country':'Country','base_rank':'Baseline','equal_rank':'Equal weights','gov_rank':'Governance focus'})
    chart(px.bar(q.sort_values('Baseline'),x='Country',y=['Baseline','Equal weights','Governance focus'],barmode='group',labels={'value':'Risk rank (1 = lowest)','variable':'Weight scenario'},color_discrete_sequence=colors))
    table(pd.DataFrame(D['risk_sensitivity']['metrics']))
    st.caption('Rank stability applies only to the tested weighting assumptions.')
    st.subheader('Interactive risk weighting lab')
    st.caption('Exploratory only: adjusts the eight existing normalized indicators; does not change the official rankings, clusters or allocation.')
    preset=st.radio('Weight starting point',['Baseline','Equal weights','Governance focus'],horizontal=True)
    defaults={'Baseline':[15,15,10,15,10,15,10,10],'Equal weights':[12.5]*8,'Governance focus':[10,10,5,10,5,20,20,20]}[preset]
    weights=[]
    cols=st.columns(2)
    for j,var in enumerate(D['risk_vars']):
        with cols[j%2]: weights.append(st.slider(var,0.0,100.0,float(defaults[j]),0.5,key=f'weight_{preset}_{j}'))
    if sum(weights)>0:
        w=[v/sum(weights) for v in weights]
        st.caption('Inputs are automatically rescaled to sum to 100%.')
        table(pd.DataFrame({'Indicator':D['risk_vars'],'Effective weight (%)':[100*v for v in w]}))
        recent=pd.DataFrame([{'Country':r['country'],'Custom score':sum(a*b for a,b in zip(r['norm'],w))} for r in D['panel'] if r['year']>=2023]).groupby('Country',as_index=False).mean()
        recent=recent.merge(c[['Country','Risk score']],on='Country')
        recent['Custom rank']=recent['Custom score'].rank(method='min').astype(int)
        recent['Baseline rank']=recent['Risk score'].rank(method='min').astype(int)
        recent['Rank change']=recent['Baseline rank']-recent['Custom rank']
        chart(bars(recent,'Custom score','Country'))
        table(recent.sort_values('Custom rank'))
        st.download_button('Download custom risk results',recent.to_csv(index=False),'custom_risk.csv','text/csv')
    else: st.warning('At least one weight must be positive.')
    st.subheader('Investment allocation scenarios')
    names=D['scenarios']['names'];sel=st.selectbox('Compare base case against',names[1:]);i=names.index(sel)
    q=pd.DataFrame([{'Country':n,'Base case':v[0],sel:v[i]} for n,v in D['scenarios']['alloc'].items()]);chart(px.bar(q.sort_values('Base case'),x=['Base case',sel],y='Country',orientation='h',barmode='group',labels={'value':'USD millions','variable':'Scenario'},color_discrete_sequence=colors))
    table(pd.DataFrame(D['scenarios']['metrics'])[['Scenario','Safety_Weight','Opportunity_Weight','Cluster_Multiplier','Weighted_Risk','Weighted_Opportunity','Compliance']])
elif page=='Investment Simulator':
    from investment_simulator import render
    render(c, D, chart, metrics)
else:
    st.write(D['risk_objective'])
    st.subheader('Risk indicators and weights');w=pd.DataFrame(D['risk_weights']);w['weight']=w.weight*100;table(w.rename(columns={'var':'Risk Indicator','category':'Risk Category','weight':'Weight (%)','direction':'Risk Direction','source':'Data Source','unit':'Unit of Measurement'}))
    st.write('Pooled min–max normalization across 78 country-year observations. Direct indicators: 100 × (x − min)/(max − min). Inverse indicators: 100 × (max − x)/(max − min). Inflation uses absolute deviation from a common 2% benchmark, not country-specific targets. Weighted sum gives annual risk; 2023–2025 averages determine rankings.')
    st.subheader('K-Means');st.write(D['kmeans']['note']);table(pd.DataFrame(D['kmeans']['k_eval']))
    st.subheader('Opportunity and allocation');st.write('Opportunity: 1 + 9 × (0.40 × normalized FDI + 0.35 × normalized manufactured exports + 0.25 × normalized LPI). Allocation risk = 1 + 9 × risk score / 100. Safety = 11 − allocation risk. Attractiveness = 60% safety + 40% opportunity, multiplied by 0.85 for cluster 2. SLSQP minimizes squared deviation from preliminary weights subject to portfolio constraints.')
    st.subheader('Sources');st.write('IMF World Economic Outlook, October 2026 (2025 partly estimated); World Bank Worldwide Governance Indicators, 2026 update; World Bank WDI and Logistics Performance Index (2022 survey, 2023 report).')
    with st.expander('Source register'):
        st.write(D['p1_sources']);table(pd.DataFrame(D['opp_dictionary'])[['Variable','Source','Source_URL','Study_Period']])
    st.subheader('Limitations and verification');table(pd.DataFrame(D['limitations']));table(pd.DataFrame(D['review_register']))
    st.caption('This dashboard displays exported team results from China_Plus_1_Dashboard.html. It does not rerun optimization or independently certify the original data.')
