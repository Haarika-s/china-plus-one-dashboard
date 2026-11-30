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
page=st.sidebar.radio('Navigate',['Executive Overview','Country Risk','Risk & Opportunity','Capital Allocation','Sensitivity Analysis','Methodology'])
st.sidebar.divider()
st.sidebar.caption('Risk data: 2020–2025 | Opportunity: 2021–2023 / LPI 2022 survey. Offline academic model; no live data.')
st.title(page)
st.caption('$300M family office • China +1 supply-chain diversification • Proposed 2027–2029 strategy')
if page=='Executive Overview':
    metrics([('Capital','$300M'),('Countries','13'),('Risk indicators','8'),('K-Means clusters','2')])
    metrics([('Diversification destinations',f"{base['Beneficiary_Exposure_Percent']:.1f}%"),('Priority countries',f"{base['Priority_Exposure_Percent']:.0f}%"),('China exposure',f"{base['China_Exposure_Percent']:.0f}%"),('Constraints',base['Constraint_Compliance'])])
    a,b=st.columns([1.4,1])
    with a:
        st.subheader('Global investment landscape')
        view=st.radio('Map view',['Country risk','Opportunity','Capital allocation','K-Means cluster'],horizontal=True)
        iso={'Poland':'POL','Germany':'DEU','South Korea':'KOR','Malaysia':'MYS','Japan':'JPN','Vietnam':'VNM','United States':'USA','China':'CHN','Thailand':'THA','Mexico':'MEX','India':'IND','Turkey':'TUR','Indonesia':'IDN'}
        m=c.assign(ISO=c.Country.map(iso), **{'K-Means cluster':'Cluster '+c.Cluster})
        field={'Country risk':'Risk (1–10)','Opportunity':'Opportunity','Capital allocation':'Allocation ($M)','K-Means cluster':'K-Means cluster'}[view]
        args=dict(data_frame=m,locations='ISO',locationmode='ISO-3',color=field,hover_name='Country',hover_data={'ISO':False,'Risk score':':.2f','Risk (1–10)':':.2f','Opportunity':':.2f','Allocation ($M)':':.2f','Weight (%)':':.2f','K-Means cluster':True})
        if view=='K-Means cluster':
            fig=px.choropleth(**args,color_discrete_map={'Cluster 1':colors[0],'Cluster 2':colors[1]})
        else:
            scale=['#0D9488','#E5C76B','#B94A48'] if view=='Country risk' else ['#E5F2F0','#0D9488','#182638']
            fig=px.choropleth(**args,color_continuous_scale=scale,range_color=(1,10) if view in ['Country risk','Opportunity'] else (0,float(m[field].max())))
        fig.update_geos(projection_type='natural earth',showframe=False,showcoastlines=True,coastlinecolor='#CBD5E1',showcountries=True,countrycolor='white',showland=True,landcolor='#E5EBF0',showocean=True,oceancolor='#F8FAFC')
        fig.update_layout(height=480,legend_title_text='Cluster',coloraxis_colorbar=dict(title=field,orientation='h',y=-0.12,len=0.75),dragmode='pan')
        chart(fig)
        st.caption('Hover over a highlighted country for scores and proposed capital. Risk uses the allocation model’s 1–10 scale; cluster membership is not a strict risk tier.')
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
    st.subheader('Investment allocation scenarios')
    names=D['scenarios']['names'];sel=st.selectbox('Compare base case against',names[1:]);i=names.index(sel)
    q=pd.DataFrame([{'Country':n,'Base case':v[0],sel:v[i]} for n,v in D['scenarios']['alloc'].items()]);chart(px.bar(q.sort_values('Base case'),x=['Base case',sel],y='Country',orientation='h',barmode='group',labels={'value':'USD millions','variable':'Scenario'},color_discrete_sequence=colors))
    table(pd.DataFrame(D['scenarios']['metrics'])[['Scenario','Safety_Weight','Opportunity_Weight','Cluster_Multiplier','Weighted_Risk','Weighted_Opportunity','Compliance']])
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
