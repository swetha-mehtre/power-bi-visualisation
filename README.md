# Sales Data Cleaning and Relationship Analysis

A Python project for cleaning sales data, enriching location fields, generating relationship-based analysis tables, creating visualizations, and running an interactive dashboard.

This repository focuses on the Python workflow only (no Power BI dependency required).

## Project Goals

- Clean and standardize raw sales data
- Normalize key categorical fields (status, deal size, territory, location names)
- Fill/repair missing state values using city-based mapping
- Add derived metrics like total price and profit
- Produce reusable CSV analysis outputs
- Generate plots and an interactive dashboard for exploration

## Repository Structure

- `sales_data_sample.csv` - Raw input dataset
- `clean_sales_data.py` - Core cleaning and standardization pipeline
- `update_state_using_city.py` - State normalization and fill logic using city
- `updated_state_using_city.py` - Entry-point wrapper for the same process
- `sales_relationships_analysis.py` - Derived metrics + relationship summary outputs
- `visualize_sales_relationships.py` - Matplotlib visual outputs from analysis tables
- `interactive_sales_dashboard.py` - Interactive Dash dashboard (Plotly)
- `sales_stats.py` - Statistical summary for the `sales` column
- `analysis_outputs/` - Generated analysis CSV files and summary JSON
- `analysis_outputs/graphs/` - Generated plot images

## Prerequisites

- Python 3.10+
- pip

## Setup

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install pandas numpy matplotlib plotly dash
```

## Recommended Run Order

Run scripts from the repository root in this order:

1. Clean the raw data

```bash
python clean_sales_data.py
```

2. Normalize/fill state values using city and produce updated cleaned file

```bash
python update_state_using_city.py
```

3. Generate relationship analysis outputs and derived columns (`total_price`, `profit`)

```bash
python sales_relationships_analysis.py
```

4. Generate static graphs from output CSVs

```bash
python visualize_sales_relationships.py
```

5. (Optional) View summary stats for sales

```bash
python sales_stats.py
```

6. (Optional) Run interactive dashboard

```bash
python interactive_sales_dashboard.py
```

Open in browser:

- http://127.0.0.1:8050

## Main Outputs

- `cleaned_data.csv`
- `cleaned_data_updated.csv`
- `cleaned_data_updated_with_profit.csv` (fallback if output file is locked)
- `cleaning_log.json`
- `analysis_outputs/summary_report.json`
- `analysis_outputs/*.csv` (city, country, company, monthly, yearly relationship tables)
- `analysis_outputs/graphs/*.png`

## Quick Validation

To verify dashboard dependencies and data loading without starting the server:

```bash
python interactive_sales_dashboard.py --check
```

## Push to GitHub (Without Power BI Files)

If you have Power BI files locally and want to exclude them from GitHub, add these patterns to `.gitignore` before commit:

```gitignore
*.pbix
*.pbit
*powerbi*
*dashboard*.pbix
```

Then commit and push:

```bash
git add .
git commit -m "Add sales data cleaning, analysis, visualization, and dashboard workflow"
git push origin <your-branch-name>
```

## Notes

- Keep file names used in scripts unchanged unless you also update the corresponding constants.
- Some duplicate CSV copies in the repo appear to be backups; they are not required for core execution.
