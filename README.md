# DataFlash — Data Cleaning & Visualisation Web App

> **A self-serve data tool that lets anyone clean, explore and visualise datasets without writing a single line of code.**

🔗 **Live App:** [dataflash-data-analytics.streamlit.app](https://dataflash-data-analytics.streamlit.app)

---

## What It Does

DataFlash is a web app built with Python and Streamlit that simplifies data cleaning and exploratory data analysis (EDA) for users without a technical background.

Upload a CSV or Excel file and DataFlash will help you:

- Identify data quality issues before cleaning begins
- Remove or fill missing values across selected columns
- Drop duplicate rows
- Rename columns and convert data types
- Visualise patterns through bar, line, scatter and distribution charts
- Export your cleaned dataset instantly

Every change is tracked so you can undo or reset to the original at any time.

---

## App Preview

### Project Info Page
![Project Info](screenshots/page1-project-info.png)

### Data Analytics Tool
![Data Analytics](screenshots/page2-data-analytics.png)

---

## Built With

| Tool | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Web app framework |
| Pandas | Data loading, cleaning and manipulation |
| NumPy | Numerical operations |
| Plotly | Interactive charts and visualisations |
| OpenPyXL | Excel file reading |
| XlsxWriter | Excel file export |

---

## Key Features

**Data Cleaning**
- Remove missing values by column or across all columns
- Fill missing values with mean, median, mode or custom value
- Remove duplicate rows
- Rename columns
- Convert data types (string, integer, float, datetime)
- Full change history with undo functionality

**Data Visualisation**
- Auto null detection across 50,000 rows
- Bar, line, scatter and distribution charts
- Column-specific visualisations
- Quick dataset overview with row count, column count, numeric columns and missing value summary

---

## How to Run Locally

**1. Clone the repo**
```bash
git clone https://github.com/znbzkrh97/dataflash-data-analytics-app.git
cd dataflash-data-analytics-app
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the app**
```bash
streamlit run DataFlash.py
```

---

## Author

**Zainab Zakirah Binti Abdul Halim**
GitHub: [znbzkrh97](https://github.com/znbzkrh97)
LinkedIn: [zainab-zakirah](https://linkedin.com/in/zainab-zakirah)
Email: znbzkrh@gmail.com
