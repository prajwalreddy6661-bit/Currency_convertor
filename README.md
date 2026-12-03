# ClearRate Currency Converter

A beginner-friendly local Flask project for converting INR, USD, EUR and GBP. It includes fixed illustrative sample rates for offline use and optional live reference rates from [Exchange Rates API](https://exchangeratesapi.io/documentation/).

## Features

- Convert all six requested directions, plus any other supported pair through the selectors.
- Switch between fixed sample rates and live reference rates.
- Keep the API key on the Flask server in a local `.env` file.
- Show the conversion rate, source and observation date.
- Swap currencies, validate amounts and keep up to five conversions in session history.
- Responsive HTML, CSS and JavaScript interface with no frontend framework.

Sample rates are illustrative and fixed in `currency_conversion.py`; they are not current quotes. Live rates are reference data and may reflect the update schedule of your API plan. They may not equal transaction prices.

## Setup on Windows

Open PowerShell in the project folder. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt with `.venv\Scripts\activate.bat`, or run `.venv\Scripts\python.exe` directly.

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Sample mode works offline. For live mode, copy `.env.example` to `.env` and set `EXCHANGE_API_KEY` to your own key. Never commit `.env` or place the key in frontend files.

Run the app with `python app.py`, then open the local address printed by Flask, usually `http://127.0.0.1:5000`.

## API notes

The app requests `GET https://api.exchangeratesapi.io/v1/latest` with the documented `access_key` query parameter and `symbols=USD,GBP,INR`. The service's EUR default base is used. Flask computes cross-rates from this response, so custom-base access is not required if the plan permits the latest endpoint. Responses are cached in memory for one hour. Missing keys, timeouts, provider errors and incomplete responses produce friendly messages; sample mode remains available.

## Tests

Run `python -m pytest`. The tests mock provider requests and do not need a real key or internet connection.

## Git learning workflow

This folder was not a Git repository or connected to a remote. To begin local tracking:

```powershell
git init
git status
git add .
git status
git commit -m "Build ClearRate currency converter"
```

`git init` starts local tracking. `git status` shows the working tree. `git add .` stages project files; `.gitignore` excludes `.env`, virtual environments, logs and temp files. `git commit` saves a local snapshot.

For the assignment, create the GitHub repository named `CurrencyConversion`, connect it as `origin`, rename the branch to `main`, then push. Create `currency-feature`, make and commit an improvement, push that branch, and open/review/merge a pull request. To synchronize later, run `git checkout main` and `git pull origin main`. Explain each command before running it. Do not push or merge without explicit confirmation.





## Currency Conversion Features

- Converts INR to USD, EUR and GBP.
- Converts USD, EUR and GBP to INR.
- Supports predefined and live exchange rates.