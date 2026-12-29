# AirWatch — Complete replacement code

## 1. Keep your dataset
Keep your existing Kaggle file at:

`data/city_day.csv`

Do not delete your dataset. The project uses the `City`, `Date`, and `AQI` columns plus pollutant columns if present.

## 2. Install packages
Open Terminal in the AirWatch project folder and run:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

If you do not have a virtual environment yet:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 3. Process data and train model
Run these commands from the main AirWatch folder, in this order:

```bash
python src/inspect_data.py
python src/data_processor.py
python src/train_model.py
python src/test_airwatch.py
```

## 4. Start the dashboard

```bash
streamlit run app.py
```

## Important data note
The commonly used Kaggle `city_day.csv` dataset is historical and ends in 2020. It must not be described as current live air quality. The prediction model estimates the next available recorded observation for a city; because dates can be missing, this may not mean the next calendar day. The optional Open-Meteo collector returns modeled/forecast air-quality data and is not an official CPCB station feed.

## Pages
- AQI Analytics
- AQI Prediction
- City Comparison
- AQI Simulator
- Health Advisory
- Reports

The duplicate `City_Comparison` page issue is avoided by keeping one file named `2_City_Comparison.py`.
