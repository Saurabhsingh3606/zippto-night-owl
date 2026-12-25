# 🌙 Zippto Night Owl — Night Operations Analysis

**India AI Open | Round 2 | Data Analyst (Build)**

## 1. Project Overview

Zippto Night Owl is a data analytics project focused on evaluating the business performance of late-night food delivery operations.

The objective is to understand night-time order behaviour, delivery economics, city-level performance, and the impact of a free-delivery experiment.

The analysis uses Python, Pandas, statistical testing, SQL reference queries, and Streamlit to convert raw operational data into business recommendations.

## 2. Business Problem

Zippto wants to understand whether its night delivery operations are financially sustainable and whether offering free delivery can improve customer activity without damaging contribution margins.

The project investigates:
- Night versus day performance.
- City-level night profitability.
- Customer ordering and repeat behaviour.
- Free-delivery experiment results.
- Operational costs and contribution margins.

## 3. Dataset

The project uses the provided Zippto Night Owl v1.1 dataset.

| File | Description |
|---|---|
| orders.csv | Order-level transaction data |
| customers.csv | Customer information |
| stores.csv | Store information |
| riders.csv | Rider information |
| experiment_assignment.csv | Customer experiment groups |
| cost_sheet.json | Operational cost information |
| cost_rider_by_hour.csv | Rider costs by hour |
| questions.md | 12 business questions and definitions |

The raw data contains duplicates, inconsistent city names, mixed UTC/IST timestamps, test orders, and refunded transactions.

## 4. Tools and Technologies

- Python
- Pandas and NumPy
- Matplotlib / Plotly
- Streamlit
- SQL (MySQL 8 reference queries)
- Jupyter Notebook
- VS Code

## 5. Project Structure

```text
Zippto_Night_Owl/
│
├── data/
│   └── raw/
│
├── notebooks/
│   └── 01_data_understanding.ipynb
│
├── sql/
│   └── night_owl_analysis.sql
│
├── dashboard/
│   └── app.py
│
├── reports/
│   ├── CFO_Recommendation_Memo.md
│   └── AI_Judgment_Report.md
│
└── README.md
```

## 6. Data Preparation

The analysis includes:
- Removing duplicate records.
- Standardising city names.
- Converting timestamps into Indian Standard Time (IST).
- Excluding test orders.
- Separating delivered orders from other statuses.
- Applying the project launch-date filter.
- Classifying Night (00:00–03:59 IST) and Day (04:00–23:59 IST) orders.

## 7. Key Findings

- Night operations generated approximately 29,343 delivered orders in the analysed period.
- Night average order value was approximately ₹475.08.
- Night contribution margin per order was approximately -₹21.52.
- Bengaluru had the strongest night contribution margin per order among the four cities.
- The free-delivery experiment increased ordering activity but significantly worsened contribution margin per assigned customer.
- The experiment did not show a statistically significant improvement in conversion.

## 8. Business Recommendation

Avoid offering universal free delivery during night hours.

Instead:
- Prioritise improving night delivery economics.
- Investigate high-cost cities.
- Use targeted promotions rather than blanket discounts.
- Monitor contribution margin, repeat orders, and conversion regularly.

## 9. How to Run the Project

### Run the notebook

Open the project in VS Code, open:

`notebooks/01_data_understanding.ipynb`

Select the Python kernel and use **Run All**.

### Run the Streamlit dashboard

Open the terminal in the project root and execute:

```bash
python -m streamlit run dashboard/app.py
```

Open the local URL displayed in the terminal.

### SQL queries

The SQL file contains MySQL 8 reference queries for additional analysis. They are provided as SQL deliverables and have not been executed against a database.

## 10. Deliverables

- Data understanding and analysis notebook.
- SQL reference queries.
- Interactive Streamlit dashboard.
- CFO recommendation memo.
- AI judgment report.

## 11. Conclusion

The analysis highlights that increasing night-time order volume does not necessarily improve business profitability. Sustainable growth requires balancing customer activity with delivery costs and contribution margins.