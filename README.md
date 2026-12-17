# BREAKINGBRN AI — Browser Web App (V1)

BTCUSDT perpetual market research and paper-backtesting prototype. Deploy on Streamlit Community Cloud so it opens from a browser URL.

## Deploy without Terminal (recommended)

1. Download and extract this ZIP on your computer.
2. Sign in to GitHub and create a new repository named `breakingbrn-ai`.
3. Keep the repository public for the simplest Community Cloud setup, or use a private repository if you explicitly authorize Streamlit to access it.
4. In the empty GitHub repository, choose **Add file → Upload files**.
5. Open the extracted `BREAKINGBRN_AI_V1` folder and upload its contents (including `.streamlit/config.toml`). Make sure `app.py`, `market_data.py`, `strategy.py`, `backtest.py`, and `requirements.txt` are in the repository root, not nested inside another folder.
6. Commit the upload to the `main` branch.
7. Open <https://share.streamlit.io/> and choose **Continue with GitHub**. Authorize Streamlit to access the repository.
8. Click **Create app** and select:
   - Repository: `YOUR_GITHUB_NAME/breakingbrn-ai`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL (optional): choose an available name such as `breakingbrn-ai`
9. Click **Deploy**. Wait for the build to finish. Your app will be available at a `*.streamlit.app` URL.

Official guide: <https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app>

## Run locally (optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## What V1 does

- Fetches public BTCUSDT USD-M Futures OHLCV candles from Binance.
- Uses 5-minute entries with 15-minute and 1-hour context.
- Displays candidate sweep/reclaim + structure-shift signals.
- Shows an illustrative risk-sized trade plan.
- Runs a simplified historical paper backtest.

## Safety and limitations

- **Paper/research only. No live order execution.** There are no exchange API-key fields and no order-placement code.
- This is a deterministic rule-based prototype, not an integrated AI model and not a verified reproduction of any educator's proprietary strategy.
- Candle-derived liquidity levels are estimates, not observed resting stop orders or full order-book liquidity.
- OHLCV-only: no order-book depth reconstruction, open interest, funding, liquidation feed, latency or realistic queue-position simulation.
- Backtest results are hypothetical and can be misleading. Validate data alignment, fees, slippage, funding, out-of-sample performance and risk controls before drawing conclusions.
- Do not add exchange secrets or API keys to this repository. Do not enable live trading based on this prototype.
- Public app URLs may be accessible to anyone who has the link. Do not enter private or sensitive information.
