import datetime
import pandas as pd
from sugarmoma_helper import *
import time
from math import log10

###############################################################
# previous things
###############################################################
#dYdX dependencies
from dydx3 import Client
from dydx3.constants import *
from dydx3.constants import POSITION_STATUS_OPEN


def get_levels_for_new_week(market_name,buffer,colinear,depth,data_depth=5):
    """
    It returns a list with all the levels (and the levels start date) for the new week and prints them on the terminal
    """

    levels_start_date = datetime.datetime.now() + datetime.timedelta(days=-data_depth)
    df = history(market_name,'m',levels_start_date.timestamp(), datetime.datetime.now().timestamp())
    if depth:prep(df,depth)
    else: prep(df)
    levels = critical_levels(df,buffer,colinear)
    levels.sort()

    print('-------------------------------')
    print(f'The levels for the day are:')
    for index in range(0,len(levels)-3,3):
        if len(levels)-index < 3: print(*[round(level,2) for level in levels[index:]],sep='  ~  ')
        else: print(*[round(level,2) for level in levels[index:index+3]],sep='  ~  ')
    print('-------------------------------')


    return levels, datetime.datetime.now()

def level_finder(levels,price):
    """
    Given a list for levels and a price it returns the level above and below.
    """
    levels.sort()
    for index, level in enumerate(levels):
        if level > price:
            if index != 0:
                return levels[index-1],level
            return None
    return None

def real_script_dy_dx(market_name:str,buffer=0.5,colinear=3,depth=120,prec_win=2,refresh=1,data_depth=5):
    """
    This is the function that we run when we actually invest our money.
    """
    market_name = market_name.upper()
    position = False

    if market_name == 'BTC' or market_name == 'ETH': max_lev = 20
    else: max_lev = 10

    market_name_ftx = market_name + '-PERP'
    market_name = market_name + '-USD'
    wins, losses = 0, 0
    
    client = Client(
        host='https://api.dydx.exchange',
        api_key_credentials={ 'key': "d16bfcdd-ddd7-c6f1-eb4e-53e96fa49454", 
                            'secret': 'fvFI0vosg7G6Q5cyOjkq_MLMfoFjM-msSbgx2DQH', 
                            'passphrase': 'l9UpVy_u-SPtA0HmF5lF'},
        stark_private_key='04f54853f07d136cda530c4d65a787f032e34028c66db4264d32707383ce81fe',
        default_ethereum_address='0xa34b4a3e1e7ed3e7fa8f76f36a02206ceae45fa0',
    )

    market_info = client.public.get_markets(market_name).data['markets'][market_name]
    ACC = -int(log10(float(market_info['tickSize'])))

    SIZEACC = int(log10(float(market_info['stepSize'])))
    if SIZEACC < 0 : SIZEACC = -SIZEACC
    else: SIZEACC = None

    minOrderSize = float(market_info['minOrderSize'])

    # get the balance and whether we have an open position
    time.sleep(0.01)
    account = client.private.get_account().data['account']
    current_balance = float(account['equity'])
    position_id = int(account['positionId'])
    balance_before_trade = current_balance

    # getting the levels for placing the trades
    levels, levels_date = get_levels_for_new_week(market_name_ftx,buffer,colinear,depth=depth,data_depth=data_depth)

    while True:

        now = datetime.datetime.now()
        time_passed = now - levels_date

        if time_passed.days >= refresh:
            try:
                # refresh the levels if it gets past the last 1 days
                levels, levels_date = get_levels_for_new_week(market_name_ftx,buffer,colinear,depth=depth,data_depth=data_depth)
                trades = 0
                continue
            except:
                print('unable to get levels', end='\r')
                continue
        
        
        # Check if we own some of the asset.
        try:
            orders = client.private.get_orders().data['orders']

        except:
            print('could not get the order history, will try again', end='\r')
            continue

        if not orders:
            # now we have the price of the asset and we have to decide which orders to place. We are going to place one 'sell' order on the levels that is exactly above the price and one 'buy' order that is on the level exactly below it, one stop loss 'sell' below the range and one stop loss 'buy' above the range. They are both limit orders and stop orders.
            try:
                current_balance = float(client.private.get_account().data['account']['equity'])
                margin = current_balance - balance_before_trade

                if margin>0:
                    wins +=1
                    print(f'win  --> + ${round(margin,2)} || {wins}/{losses} || {round(wins*100/(wins+losses),2)} win rate')
                elif margin==0:
                    print('no orders yet',end='\r')
                else:
                    losses +=1
                    print(f'loss --> - ${round(abs(margin),2)} || {wins}/{losses} || {round(wins*100/(wins+losses),2)} win rate')


                balance_before_trade = current_balance
                time.sleep(0.01)
                current_price = float(client.public.get_markets(market_name).data['markets'][market_name]['indexPrice'])
                result = level_finder(levels,current_price)
            except:
                print('could not get the current balance or current price, trying again', end='\r')
                continue
        
            if result:
                try:
                    buy_lev, sell_lev = result
                    buy_lev = round(buy_lev,ACC)
                    sell_lev = round(sell_lev,ACC)

                    stop_loss_down = buy_lev - (sell_lev - buy_lev) / 2
                    stop_loss_up = sell_lev + (sell_lev - buy_lev) / 2

                    # the size has to be such that the precentage win is always as prec_win
                    prec = (sell_lev - buy_lev)*100/buy_lev
                    leverage = prec_win / prec
                    # making sure the order does not push our account below collaterization
                    if leverage >= max_lev / 2: leverage = max_lev / 2 - 0.1

                    size = round((current_balance) * leverage / sell_lev,SIZEACC)

                    # making sure that the order is not too small
                    if size < minOrderSize: size = minOrderSize
                    size = str(size)

                    
                    stop_loss_down = round(stop_loss_down,ACC)
                    stop_loss_up = round(stop_loss_up,ACC)
                    
                    client.private.create_order(
                        position_id=position_id, # required for creating the order signature
                        market=market_name,
                        side=ORDER_SIDE_SELL,
                        order_type=ORDER_TYPE_STOP,
                        post_only=False,
                        size=size,
                        trigger_price=str(round(stop_loss_down+10**(-ACC),ACC)),
                        price=str(stop_loss_down),
                        limit_fee='0.0005',
                        expiration_epoch_seconds=time.time()+5259487,
                        )
                    client.private.create_order(
                        position_id=position_id, # required for creating the order signature
                        market=market_name,
                        side=ORDER_SIDE_BUY,
                        order_type=ORDER_TYPE_STOP,
                        post_only=False,
                        size=size,
                        trigger_price=str(round(stop_loss_up-10**(-ACC),ACC)),
                        price=str(stop_loss_up),
                        limit_fee='0.0005',
                        expiration_epoch_seconds=time.time()+5259487,
                        )

                    client.private.create_order(
                        position_id=position_id, # required for creating the order signature
                        market=market_name,
                        side=ORDER_SIDE_BUY,
                        order_type=ORDER_TYPE_LIMIT,
                        post_only=False,
                        size=size,
                        price=str(buy_lev),
                        limit_fee='0.0005',
                        expiration_epoch_seconds=time.time()+5259487,
                        )

                    client.private.create_order(
                        position_id=position_id, # required for creating the order signature
                        market=market_name,
                        side=ORDER_SIDE_SELL,
                        order_type=ORDER_TYPE_LIMIT,
                        post_only=False,
                        size=size,
                        price=str(sell_lev),
                        limit_fee='0.0005',
                        expiration_epoch_seconds=time.time()+5259487,
                        )
                    print('orders have been placed', end='\r')
                except:
                    print('could not place orders correctly, trying again')
                    client.private.cancel_all_orders()
                    continue

        
        if len(orders) == 2:
            # that means that the asset was sold either gotten profit or lost. So we have to clear all the orders and get ready to buy the next one.
            client.private.cancel_all_orders()
            sleep(25)

        sleep(1)


market = str(input("which market do you want to trade in: "))
precent = int(input("what precentage do you want to win: "))
refresh = int(input("every how many days do you want to refresh the levels: "))
data_depth = int(input("how many days back do you want to look: "))
custom = str(input("do you want to have custom settings? (y/n): "))
if custom.lower() == 'n': real_script_dy_dx(market,prec_win=precent,refresh=refresh,data_depth=data_depth) 

else: 
    buffer = float(input('what buffer do you want: '))
    colinear = int(input('how many colinear points do you want: '))
    depth = int(input('what depth do you want: '))
    
    
    real_script_dy_dx(market,prec_win=precent,buffer=buffer,colinear=colinear,depth=depth,refresh=refresh,data_depth=data_depth) 

