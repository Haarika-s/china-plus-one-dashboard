"""Exploratory simulator; independent of official allocation model."""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


def simulate(returns, amounts, months, seed=42, paths=10000):
    # Joint monthly bootstrap preserves observed cross-stock dependence.
    rng = np.random.default_rng(seed)
    values = np.broadcast_to(amounts, (paths, len(amounts))).copy()
    history = [np.full(paths, amounts.sum())]
    for _ in range(months):
        values *= 1 + returns[rng.integers(len(returns), size=paths)]
        history.append(values.sum(axis=1))
    return np.array(history)


def render(c, D, chart, metrics):
    root = Path(__file__).parent
    st.caption('Exploratory financial analysis • USD millions • Offline team data')
    st.info('Historical performance and simulated outcomes are not forecasts. Changes here never modify Portfolio C or the country risk model.')
    try:
        companies = pd.read_csv(root/'simulator_companies.csv', dtype={'Ticker':str})
        returns = pd.read_csv(root/'simulator_returns.csv', index_col='Month')
    except (OSError, ValueError) as e:
        st.error(f'Simulator data unavailable: {e}'); return
    scope = st.radio('Investment scope',['Full portfolio','Selected countries'],horizontal=True)
    selected = sorted(companies.Country.unique()) if scope=='Full portfolio' else st.multiselect('Countries',sorted(companies.Country.unique()),default=['Germany'])
    if not selected: st.warning('Select at least one country.'); return
    q = companies[companies.Country.isin(selected)].copy()
    q = q.rename(columns={'Proposed_Allocation_Millions':'Portfolio C ($M)'})
    q['Investment ($M)'] = q['Portfolio C ($M)']
    st.subheader('Build your investment')
    st.caption('Edit each stock amount; enter zero to exclude it. Defaults are the original equal-within-country allocations.')
    edited = st.data_editor(q,hide_index=True,use_container_width=True,disabled=['Country','Company','Ticker','Portfolio C ($M)'],column_config={'Investment ($M)':st.column_config.NumberColumn(min_value=0.0,max_value=300.0,format='%.4f')},key='sim_editor_'+scope+'_'+','.join(selected))
    if edited['Investment ($M)'].isna().any(): st.warning('Enter every investment amount.'); return
    active = edited[edited['Investment ($M)']>0].copy()
    amounts = active['Investment ($M)'].to_numpy(float)
    total = amounts.sum()
    if total<=0 or total>300.001: st.warning('Enter positive investments totaling no more than $300M.'); return
    by = active.groupby('Country')['Investment ($M)'].sum().reindex(c.Country,fill_value=0)
    weights = by.to_numpy()/total
    metrics([('Invested',f'${total:.2f}M'),('Unallocated capital',f'${max(0,300-total):.2f}M'),('Countries funded',str(int((by>0).sum()))),('Stocks funded',str(len(active)))])
    metrics([('Country risk (1–10)',f"{weights @ c['Risk (1–10)'].to_numpy():.2f}"),('Opportunity',f"{weights @ c.Opportunity.to_numpy():.2f}"),('Country HHI',f'{weights @ weights:.3f}'),('China share',f'{100*by.get("China",0)/total:.2f}%')])
    if scope=='Full portfolio' and abs(total-300)<.001:
        priority=c.Quadrant.eq('Priority Investment').to_numpy(); limited=c.Quadrant.eq('Limited Exposure').to_numpy(); dest=c.Role.eq('Diversification destination').to_numpy()
        checks=[('Maximum country',weights.max(),.15,'max'),('China',by.get('China',0)/total,.05,'max'),('Priority countries',weights[priority].sum(),.65,'min'),('Diversification destinations',weights[dest].sum(),.50,'min'),('Limited exposure maximum',max(weights[limited],default=0),.05,'max')]
        st.dataframe(pd.DataFrame([{'Rule':n,'Actual (%)':100*v,'Limit (%)':100*l,'Status':'PASS' if (v<=l+1e-6 if op=='max' else v>=l-1e-6) else 'FAIL'} for n,v,l,op in checks]),hide_index=True,use_container_width=True)
    else: st.caption('Full-portfolio constraints are not assessed for partial investments. Risk and opportunity are weighted over invested capital only.')
    st.download_button('Download custom holdings',edited.to_csv(index=False),'custom_holdings.csv','text/csv')
    tickers=active.Ticker.tolist()
    if not set(tickers).issubset(returns.columns): st.error('Missing historical returns for selected stocks.'); return
    r=returns[tickers].apply(pd.to_numeric,errors='coerce')
    if r.isna().any().any() or (r<-1).any().any() or not np.isfinite(r.to_numpy()).all(): st.error('Invalid or missing return data; simulation stopped.'); return
    st.subheader('Historical replay')
    st.caption('Retrospective buy-and-hold replay using today’s illustrative stock universe; hindsight bias applies. No fees or taxes.')
    start,end=st.select_slider('Historical return months',options=r.index.tolist(),value=(r.index[0],r.index[-1]))
    hist=r.loc[start:end]; vals=(1+hist).cumprod().mul(amounts,axis=1).sum(axis=1)
    growth=pd.concat([pd.Series([total],index=[str(pd.Period(start,freq='M')-1)]),vals]); drawdown=growth/growth.cummax()-1
    metrics([('Ending value',f'${vals.iloc[-1]:.2f}M'),('Total return',f'{100*(vals.iloc[-1]/total-1):.2f}%'),('Annualized return',f'{100*((vals.iloc[-1]/total)**(12/len(hist))-1):.2f}%'),('Max monthly drawdown',f'{100*drawdown.min():.2f}%')])
    chart(px.line(x=growth.index,y=growth.values,labels={'x':'Month','y':'Value ($M)'}))
    st.subheader('Future outcome simulation')
    years=st.slider('Investment horizon (years)',1,10,3)
    calibration=r.loc['2020-01':'2024-12']
    st.caption(f'10,000 joint monthly bootstrap paths, calibrated on {len(calibration)} months ({calibration.index[0]}–{calibration.index[-1]}). Immediate buy-and-hold investment; no staged deployment, fees, taxes or cash returns. Historical dependence is retained within each sampled month, not across months.')
    if st.button('Run simulation',type='primary'):
        paths=simulate(calibration.to_numpy(),amounts,years*12)
        p=np.percentile(paths,[5,50,95],axis=1); terminal=paths[-1]; loss=(terminal<total).mean(); tail=terminal[terminal<=p[0,-1]]
        metrics([('Median ending value',f'${p[1,-1]:.2f}M'),('5th percentile',f'${p[0,-1]:.2f}M'),('95th percentile',f'${p[2,-1]:.2f}M'),('Simulated loss probability',f'{100*loss:.1f}%')])
        chart(px.line(pd.DataFrame({'Month':np.arange(len(paths)),'5th percentile':p[0],'Median':p[1],'95th percentile':p[2]}),x='Month',y=['5th percentile','Median','95th percentile'],labels={'value':'Portfolio value ($M)','variable':'Outcome'}))
        chart(px.histogram(x=terminal,nbins=50,labels={'x':'Terminal value ($M)'}))
        st.write(f'Average ending value in worst 5% of paths: **${tail.mean():.2f}M**.')
        st.warning('These percentiles and loss probabilities are conditional on the historical bootstrap assumptions, not real-world guarantees. Regime shifts and extreme events may be absent from the sample.')
    st.caption('Source: team Part 3 backup, final_company_portfolio.csv and monthly_usd_returns.csv. Historical price/FX and company due diligence have not been independently certified.')
