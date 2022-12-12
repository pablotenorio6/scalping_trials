import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
import numpy as np


#Get RSI Indicator from candle data
async def get_rsi(candle_data):
    try:
        my_columns = ['fecha', 'high', 'low', 'close']
        candle_data = pd.DataFrame([
                [datetime.fromtimestamp(data[0] / 1000),
                 data[2],
                 data[3],
                 data[4]
                 ]
            for data in candle_data],
            columns=my_columns)
        delta = pd.to_numeric(candle_data['close']).diff()
        up = delta.clip(lower=0)
        down = -1 * delta.clip(upper=0)
        ema_up = up.ewm(com=13, adjust=False).mean()
        ema_down = down.ewm(com=13, adjust=False).mean()
        candle_data['RSI'] = 100 - (100 / (1 + ema_up / ema_down))
        return candle_data

    except Exception:
        raise

#Get MACD Indicator
async def get_macd(pf):
    try:
        macd_df = pd.DataFrame()
        f_ema = pf.precio.ewm(span=13).mean()
        s_ema = pf.precio.ewm(span=21).mean()
        macd_df['MACD'] = f_ema - s_ema
        macd_df['SIGNAL'] = macd_df['MACD'].rolling(9).mean() if macd_df['MACD'].size > 9 else macd_df['MACD']
        return macd_df

    except Exception:
        raise

#Return upper and lower bollinger bands based on sma-20
async def bollinger_bands(pf):
    try:
        sma = pf.precio.rolling(20).mean()
        upperband = sma + np.std(pd.to_numeric(pf.precio))*2
        lowerband = sma - np.std(pd.to_numeric(pf.precio))*2
        return[upperband, lowerband]
    except Exception:
        raise

async def sma_ribbon(pf):
    try:
        sma_5 = pf.precio.rolling(5).mean()
        sma_8 = pf.precio.rolling(8).mean()
        sma_13 = pf.precio.rolling(13).mean()
        return [sma_5, sma_8, sma_13]
    except Exception:
        raise
async def get_ema(pf, span):
    return pf.precio.ewm(span=span).mean()

#Get average price based on our volume
async def get_average_price(book_order, volume):
    try:
        buy_price = 0
        buy_trading_volume = 0
        buy_deep = 0
        sell_price = 0
        sell_trading_volume = 0
        sell_deep = 0
        for buy_data in book_order['bids']:
            buy_deep += 1
            if buy_trading_volume + float(buy_data[1]) < volume:
                buy_price = buy_price + float(buy_data[1])*float(buy_data[0])
                buy_trading_volume = buy_trading_volume + float(buy_data[1])
            else:
                buy_price = buy_price + float(buy_data[0])*(volume - buy_trading_volume)
                break
        buy_price = buy_price/volume
        for sell_data in book_order['bids']:
            sell_deep += 1
            if sell_trading_volume + float(sell_data[1]) < volume:
                sell_price = sell_price + float(sell_data[1])*float(sell_data[0])
                sell_trading_volume = sell_trading_volume + float(sell_data[1])
            else:
                sell_price = sell_price + float(sell_data[0])*(volume - sell_trading_volume)
                break
        sell_price = sell_price/volume
        return (buy_price+sell_price)/2

    except Exception:
        raise

#Get resume of last trade
async def resume_trade(buy, sell, volume, status, signals):
    try:
        buy_time = datetime.fromtimestamp(buy['transactTime']/1000)
        sell_time = datetime.fromtimestamp(sell['transactTime']/1000)
        proccess = 'Take-Profit' if status == 2 else 'Stop-Loss' if status == 3 else 'MACD' if status == 4 else 'Bollinger'
        buy_price = sum([float(i['price'])*float(i['qty']) for i in buy['fills']])/volume
        sell_price = sum([float(i['price'])*float(i['qty']) for i in sell['fills']])/volume
        buy_signal = signals[-2][1] if len(signals) > 1 else 0
        sell_signal = signals[-1][1] if len(signals) > 1 else 0
        return {'BTime': buy_time, 'STime': sell_time, 'BSignal': buy_signal, 'BPrice': buy_price, 'SSignal': sell_signal, 'SPrice': sell_price, 'Rev': (sell_price-buy_price)*volume, 'Closed': proccess}

    except Exception:
        raise


# Plot data
async def plot_data(btc_data):
    try:
        pf = pd.DataFrame(btc_data)
        pf['10dayEWM'] = pf.precio.ewm(span=10).mean()
        pf['20dayEWM'] = pf.precio.ewm(span=20).mean()
        pf['SMA-5'] = pf.precio.rolling(5).mean()
        pf['SMA-8'] = pf.precio.rolling(8).mean()
        pf['SMA-13'] = pf.precio.rolling(13).mean()
        pf['B_UP'] = (await bollinger_bands(pf))[0]
        pf['B_DOWN'] = (await bollinger_bands(pf))[1]
        plt.plot(pd.to_numeric(pf['precio']), label='Precio')
        plt.plot(pd.to_numeric(pf['B_UP'] ), label='Bollinger-Up')
        plt.plot(pd.to_numeric(pf['B_DOWN']), label='Bollinger-Down')
        plt.plot(pd.to_numeric(pf['SMA-5']), label='SMA-5')
        plt.plot(pd.to_numeric(pf['SMA-8']), label='SMA-8')
        plt.plot(pd.to_numeric(pf['SMA-13']), label='SMA-13')
        plt.ylim(min(pd.to_numeric(pf['precio'])) , max(pd.to_numeric(pf['precio'])))
        plt.legend(loc=2)
        plt.draw()
        plt.pause(0.0001)
        plt.clf()

    except Exception:
        raise