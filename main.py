import logging
import pandas as pd
import os
import asyncio
import math
import time
import json
from datetime import datetime
from binance import AsyncClient, DepthCacheManager, BinanceSocketManager
import postgres_utils as pg
import technical_utils as tu



logging.basicConfig(format='%(asctime)s %(levelname)s %(message)s', level=logging.INFO)

key = os.getenv('API_KEY', '')
secret = os.getenv('SECRET', '')
testing_key = os.getenv('TESTING_KEY', '')
testing_secret = os.getenv('TESTING_SECRET', '')
num_orders = os.getenv('NUM_ORDERS', '1000')
STOP_LOSS = float(os.getenv('STOP_LOSS', '0.0003'))
PROFIT = float(os.getenv('PROFIT', '0.0003'))
trading_volume = float(os.getenv('VOLUME', '0.1'))

async def evaluate_data(client, btc_data, signals, state):
    try:
        #Triying to eliminate false indicators (Just 1 period)
        pf = pd.DataFrame(btc_data)

        #Indicators
        macd_df = await tu.get_macd(pf)
        bollinger_bands = await tu.bollinger_bands(pf)
        upper_bollinger, lower_bollinger = bollinger_bands[0], bollinger_bands[1]
        total_ribbon = await tu.sma_ribbon(pf)
        sma_5, sma_8, sma_13 = total_ribbon[0], total_ribbon[1], total_ribbon[2]

        # Triying sma ribbon strategy + rsi for entering, bollinger and rsi for exit
        # Adding some volatility condition
        if state[0] == 0 and (float(max(pf.precio))-float(min(pf.precio)) > 15) and (sma_5.iat[-1]>sma_8.iat[-1]>sma_13.iat[-1]) and ((sma_5.iat[-2]>sma_8.iat[-2]>sma_13.iat[-2]) == False and (await tu.get_rsi(await client.get_klines(symbol='BTCUSDT', interval=AsyncClient.KLINE_INTERVAL_1MINUTE))).RSI.iat[-1] < 50):
            state[0] = 2
            signals.append([pf.fecha.iat[-1], pf.precio.iat[-1], 'Buy'])
            return 1

        # To sell
        # Check if actual prize goes down stop-loss (-STOP_LOSS%)
        # Check if actual prize goes above stop-loss (PROFIT%)
        # Check if SIGNAL crosses MACD
        # Check if prize goes above uper bollinger
        elif(state[0] == 2):
            #Stop-Loss
            if (float(pf.precio.iat[-1]) - float(signals[-1][1])>PROFIT*float(signals[-1][1])):
                state[0] = 0
                signals.append([pf.fecha.iat[-1], pf.precio.iat[-1], 'Sell'])
                return 2
            #Take-Profit
            if (float(signals[-1][1])-float(pf.precio.iat[-1])>STOP_LOSS*float(signals[-1][1])):
                state[0] = 0
                signals.append([pf.fecha.iat[-1], pf.precio.iat[-1], 'Sell'])
                return 3
            #Indicator Ribbon
            # elif (sma_5.iat[-1]<sma_8.iat[-1]<sma_13.iat[-1]) and ((sma_5.iat[-2]<sma_8.iat[-2]<sma_13.iat[-2]) == False):
            #     state[0] = 0
            #     signals.append([pf.fecha[pf.size/2-1], pf.precio[pf.size/2-1], 'Sell'])
            #     return 4
            #Indicator Bollinger
            elif float(pf.precio.iat[-1]) > upper_bollinger.iat[-1]:
                state[0] = 0
                signals.append([pf.fecha[pf.size/2-1], pf.precio[pf.size/2-1], 'Sell'])
                return 5
        return 0

    except Exception:
        raise

async def main():
    #Trade variables
    signals = []
    state = [0]
    orders = []
    buy_orders = []
    sell_orders = []

    #Iterator for orders sample
    orders_done = 0

    #Binance data
    api_key = key
    api_secret = secret
    client = await AsyncClient.create(api_key=testing_key, api_secret=testing_secret, testnet=True)
    initial_stock = float((await client.get_asset_balance(asset='USDT'))['free'])

    while orders_done < int(num_orders):
        try:
            # Getting buy/sell price from orderbook
            startime = datetime.now()
            price = await client.get_order_book(symbol="BTCUSDT", limit=10)
            real_price = await tu.get_average_price(price, trading_volume)

            #Because the book changes are slower than our program, we wait till there is a change to insert new data
            if real_price != float(await pg.get_last_price()):

                # Save new data in local database
                await pg.save_data({'price': real_price, 'symbol': "BTCUSDT"})

                # Check indicators
                status = await evaluate_data(client, await pg.last_values(), signals, state)

                #Create Orders if needed
                if status == 1:
                    buy_orders.append(await client.order_market_buy(
                        symbol='BTCUSDT',
                        quantity=trading_volume))
                elif status == 2 or status == 3 or status == 4 or status == 5:
                    sell_orders.append(await client.order_market_sell(
                        symbol='BTCUSDT',
                        quantity=trading_volume))
                    orders.append(await tu.resume_trade(buy_orders[-1], sell_orders[-1], trading_volume, status, signals))
                    await pg.insert_orders(orders[-1])
                    orders_done += 1
                    logging.info({'Revenue last orden': orders[-1]['Rev'], 'Asset Value': float((await client.get_asset_balance(asset='USDT'))['free'])})
                    logging.info({'Teorico': sum([i['Rev'] for i in orders]), 'From API': float((await client.get_asset_balance(asset='USDT'))['free'])-initial_stock})
                #logging.info(datetime.now()-startime)

        except Exception as e:
            logging.exception(e)
            await client.close_connection()
            time.sleep(30)
            client = await AsyncClient.create(api_key=testing_key, api_secret=testing_secret, testnet=True)

    await client.close_connection()
    final_stock = float((await client.get_asset_balance(asset='USDT'))['free'])
    logging.info('Revenue final: ', final_stock-initial_stock)

async def trial():
    client = await AsyncClient.create(api_key=testing_key, api_secret=testing_secret, testnet=True)
    while True:
        price = await client.get_order_book(symbol="BTCUSDT", limit=10)
        real_price = await tu.get_average_price(price, trading_volume)

        # Because the book changes are slower than our program, we wait till there is a change to insert new data
        if real_price != float(await pg.get_last_price()):
            # Save new data in local database
            await pg.save_data({'price': real_price, 'symbol': "BTCUSDT"})
            await tu.plot_data(await pg.last_values())
            time.sleep(0.2)




if __name__ == '__main__':
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
