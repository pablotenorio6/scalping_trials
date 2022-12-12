import logging
import os
import psycopg2
import psycopg2.extras
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
import pytz

tzspain = pytz.timezone("Europe/Madrid")

DDBB_INFO = {
    "user": os.getenv('POSTGRES_USER', 'postgres'),
    "password": os.getenv('POSTGRES_PASSWORD', ''),
    "host": os.getenv('POSTGRES_HOST', 'localhost'),
    "port": os.getenv('POSTGRES_PORT', 5432),
    "database": os.getenv('POSTGRES_DB', 'postgres')
}


async def save_data(data):
    try:
        with psycopg2.connect(**DDBB_INFO) as con:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                query = f'''insert into public.binance_data(fecha, precio, symbol)
                            values('{datetime.now(tz=tzspain)}', '{data['price']}', '{data['symbol']}')'''
                cur.execute(query)
                return []
    except Exception as e:
        logging.exception(e)

async def get_last_price():
    try:
        with psycopg2.connect(**DDBB_INFO) as con:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                query = f'''select precio
                            from public.binance_data
                            order by fecha desc limit 1'''
                cur.execute(query)
                data = cur.fetchone()
                precio = data['precio'] if data is not None else 0
                return precio
    except Exception as e:
        logging.exception(e)

async def get_last_hour():
    try:
        with psycopg2.connect(**DDBB_INFO) as con:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                query = f'''
                            with ct1 as (select fecha, precio
                            from public.binance_data
                            where fecha > now() - interval '30 minutes')
                            select *
                            from ct1 
                            order by fecha asc'''
                cur.execute(query)
                datos = cur.fetchall()
                return datos
    except Exception as e:
        logging.exception(e)

async def last_values():
    try:
        with psycopg2.connect(**DDBB_INFO) as con:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                query = f'''
                            with ct1 as (select fecha, precio
                            from public.binance_data
                            order by fecha desc limit 200)
                            select *
                            from ct1 
                            order by fecha asc'''
                cur.execute(query)
                datos = cur.fetchall()
                return datos
    except Exception as e:
        logging.exception(e)

async def insert_orders(data):
    try:
        with psycopg2.connect(**DDBB_INFO) as con:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                query = f'''insert into public.orders (b_time, b_signal, b_price, s_time, s_signal, s_price, revenue, order_type)
                        values ('{data['BTime']}', {data['BSignal']}, {data['BPrice']}, '{data['STime']}', {data['SSignal']}, {data['SPrice']}, {data['Rev']}, '{data['Closed']}')    '''
                cur.execute(query)
                return 0
    except Exception as e:
        logging.exception(e)