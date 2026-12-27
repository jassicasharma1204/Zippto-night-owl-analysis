# Zippto Night Owl analysis
1. Unzip the competition dataset's `orders.csv`, `customers.csv`, `stores.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv` into `data/`.
2. `pip install -r requirements.txt`
3. `python analysis.py && python make_report.py` (rebuilds `outputs/` and `report/`)
4. `streamlit run app.py`

Or run everything in `night_owl.ipynb` (Colab or Jupyter).

- `sql/01_clean.sql`, `sql/02_questions.sql`: cleaning and the 12 queries (DuckDB)
- `report/report.pdf`, `report/cfo_memo.pdf`
- Live dashboard: https://zippto-night-owl-analysis-1204.streamlit.app/
