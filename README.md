# China +1 | Investment Intelligence

Six-section Streamlit dashboard for the NYU country risk project. Data extracted from the team's uploaded China_Plus_1_Dashboard.html; no HTML is needed to run this app. Exported results are preserved, not independently certified. Company and industry allocations remain conditional on due diligence.

## Run locally

Open Terminal in this folder, then run:

```sh
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Deploy

Upload app.py, data.json, requirements.txt and .streamlit/config.toml to a GitHub repository. Connect the repository at https://share.streamlit.io and select app.py as the entry point. Obtain team permission before publishing coursework or shared data.

## Scope

Six pages: overview, country risk, risk and opportunity, capital allocation, sensitivity, methodology. No live market data or optimization. The original company explorer, backtests, deployment and simulators are intentionally omitted. Country allocation uses unrounded model values; industry data retain the original $100 rounding discrepancy.
