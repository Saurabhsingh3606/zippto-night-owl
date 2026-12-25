# Zippto Night Owl — AI Judgment Report

## 1. How AI Helped in This Project

AI was used as an assistance tool during the project to improve productivity and support technical decision-making.

Its main contributions included:

- **Python assistance:** Helped structure data-cleaning and analysis code.
- **SQL and data analysis:** Supported the development of business questions and analytical approaches.
- **Debugging:** Helped identify and resolve Python errors and file-path issues.
- **Dashboard development:** Assisted in creating Streamlit visualisations, KPI cards and interactive filters.
- **Business interpretation:** Helped translate analytical results into understandable business recommendations.
- **Documentation:** Assisted in preparing the CFO recommendation memo and project documentation.

## 2. How AI Outputs Were Validated

AI-generated suggestions were not accepted blindly.

The following validation methods were used:

1. Checked Python code by running it and examining the output.
2. Compared calculated KPIs with the underlying dataset.
3. Verified order counts, GMV, average order value and contribution margin.
4. Checked experiment results against the calculated control and treatment group metrics.
5. Reviewed dashboard charts and tables to ensure they represented the intended calculations.
6. Used statistical test results to distinguish meaningful experimental effects from differences that could occur by chance.

## 3. An AI Error and Its Correction

During dashboard development, an initial AI suggestion used a relative data path:

`../data/raw/orders.csv`

However, the dashboard produced a `FileNotFoundError` because Streamlit was being launched from the project root rather than the notebook directory.

**Correction:** The data-loading logic was changed to use Python's `pathlib` and the location of the dashboard file:

`Path(__file__).resolve().parent.parent`

This made the data path independent of the terminal's current working directory.

Another example occurred during chart styling: an initial suggestion assumed the chart variable was named `fig`, while the actual variable was `fig_orders`. This was corrected after checking the existing code.

These examples demonstrate why AI-generated code must be checked against the actual project environment.

## 4. Limitations of AI

- AI
