import pandas as pd
import requests
from sqlalchemy import create_engine
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv
from pathlib import Path

# Configurações de Banco
env_path = Path(__file__).resolve().parent.parent / 'config' / '.env'
load_dotenv(env_path)

user = os.getenv('user')
password = os.getenv('password')
database = os.getenv('database')
host = 'localhost'

engine = create_engine(f"postgresql+psycopg2://{user}:{quote_plus(password)}@{host}:5432/{database}")

def run_backfill():
    print("⏳ Buscando histórico de 30 dias de Fortaleza...")
    
    # API gratuita do Open-Meteo para dados históricos por hora
    url = (
        "https://api.open-meteo.com/v1/forecast?"
        "latitude=-3.7227&longitude=-38.5247&past_days=30&forecast_days=0"
        "&hourly=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,surface_pressure,wind_speed_10m,cloud_cover"
        "&timezone=America%2FFortaleza"
    )
    
    response = requests.get(url)
    data = response.json()
    
    # Transforma o JSON em DataFrame
    df_history = pd.DataFrame(data['hourly'])
    
    # Renomeando colunas do Open-Meteo
    df_history = df_history.rename(columns={
        'time': 'datetime',
        'temperature_2m': 'temperature',
        'relative_humidity_2m': 'humidity',
        'apparent_temperature': 'feels_like',
        'precipitation': 'rain.1h',
        'surface_pressure': 'pressure',
        'wind_speed_10m': 'wind_speed',
        'cloud_cover': 'clouds'
    })
    
    df_history['datetime'] = pd.to_datetime(df_history['datetime'])
    
    # Preenchendo as colunas estáticas para não quebrar a tabela do banco
    df_history['city_name'] = 'Fortaleza'
    df_history['city_id'] = 6320062
    df_history['country'] = 'BR'
    df_history['latitude'] = -3.7227
    df_history['longitude'] = -38.5247
    
    print("Inserindo dados no PostgreSQL...")
    df_history.to_sql('fortaleza_weather', con=engine, if_exists='append', index=False)
    
    print(f"✅ Backfill concluído! {len(df_history)} registros históricos adicionados.")

if __name__ == "__main__":
    run_backfill()