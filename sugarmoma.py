import datetime
import pandas as pd
from client import FtxClient
from local_settings import ftx as settings
from sugarmoma_helper import *

###############################################################
# previous things
###############################################################

def get_levels_for_new_week(market_name,buffer,colinear,depth):
    """
    It returns a list with all the levels (and the levels start date) for the new week and prints them on the terminal
    """

    levels_start_date = datetime.datetime.now() + datetime.timedelta(days=-5)
    df = history(market_name,'m',levels_start_date.timestamp(), datetime.datetime.now().timestamp())
    if depth:prep(df,depth)
    else: prep(df)
    levels = critical_levels(df,buffer,colinear)
    levels.sort()

    print('-------------------------------')
    print(f'The levels for the week are:')
    for index in range(0,len(levels)-3,3):
        if len(levels)-index < 3: print(*[round(level,2) for level in levels[index:]],sep='  ~  ')
        else: print(*[round(level,2) for level in levels[index:index+3]],sep='  ~  ')
    print('-------------------------------')
    print(f'No trades this week yet...')


    return levels, levels_start_date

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

def real_script(market_name,buffer=0.4,colinear=8,depth=None,subaccount_name=None):
    """
    This is the function that we run when we actually invest our money.
    """
    LINE_UP = '\033[1A'
    LINE_CLEAR = '\x1b[2K'
    
    wins, losses = 0, 0
    # setting up
    client = FtxClient(api_key=settings['api_key'], api_secret=settings['api_secret'],subaccount_name=subaccount_name)

    current_balance = client.get_total_usd_balance()
    balance_before_trade = current_balance

    # getting the levels for placing the trades
    levels, levels_start_date = get_levels_for_new_week(market_name,buffer,colinear,depth=depth)

    while True:

        now = datetime.datetime.now()
        time_passed = now - levels_start_date

        if time_passed.days > 10:
            # refresh the levels if it gets past the last 5 days
            levels, levels_start_date = get_levels_for_new_week(market_name,buffer,colinear,depth=depth)
            trades = 0
            continue
        
        
        # Check if we own some of the asset.
        open_orders = client.get_open_orders(market_name)
        cond_orders = client.get_conditional_orders(market=market_name)
        
        orders = open_orders + cond_orders

        if not orders:
            # now we have the price of the asset and we have to decide which orders to place. We are going to place one 'sell' order on the levels that is exactly above the price and one 'buy' order that is on the level exactly below it, one stop loss 'sell' below the range and one stop loss 'buy' above the range. They are both limit orders and stop orders.
            current_balance = client.get_total_usd_balance()
            
            margin = current_balance - balance_before_trade

            if margin>0:
                wins +=1
                print(f'win --> + ${margin} || {wins}/{losses} || {wins*100/(wins+losses)} win rate')
            elif margin==0:
                print('placed the first orders')
            else:
                losses +=1
                print(f'loss --> - ${abs(margin)} || {wins}/{losses} || {wins*100/(wins+losses)} win rate')



            balance_before_trade = current_balance
            current_price = get_ask_price(market_name)
            result = level_finder(levels,current_price)

            if result:
                buy_lev, sell_lev = result

                stop_loss_down = buy_lev - (sell_lev - buy_lev) / 2
                stop_loss_up = sell_lev + (sell_lev - buy_lev) / 2

                size = current_balance / sell_lev

                client.place_order(market=market_name,side='buy',price=buy_lev,size=size,type='limit')
                client.place_conditional_order(market=market_name,side='sell',trigger_price=stop_loss_down,size=size,type='stop')

                
                client.place_order(market=market_name,side='sell',price=sell_lev,size=size,type='limit')
                client.place_conditional_order(market=market_name,side='buy',trigger_price=stop_loss_up,size=size,type='stop')



       

        if len(orders) == 2:
            # that means that the asset was sold either gotten profit or lost. So we have to clear all the orders and get ready to buy the next one.
            client.cancel_orders(market_name)
            sleep(60)

        
        sleep(30)
        
def prev_real_script(market_name,buffer=0.4,colinear=8,subaccount_name=None):
    """
    This is the function that we run when we actually invest our money.
    """
    LINE_UP = '\033[1A'
    LINE_CLEAR = '\x1b[2K'
    
    trades = 0
    # setting up
    client = FtxClient(api_key=settings['api_key'], api_secret=settings['api_secret'],subaccount_name=subaccount_name)
    current_balance = client.get_total_usd_balance()

    # getting the levels for placing the trades
    levels, levels_start_date = get_levels_for_new_week(market_name,buffer,colinear)

    while True:

        now = datetime.datetime.now()
        time_passed = now - levels_start_date

        if time_passed.days > 14:
            # refresh the levels if it gets past the last 7 days
            levels, levels_start_date = get_levels_for_new_week(market_name,buffer,colinear)
            trades = 0
            continue
        
        
        # Check if we own some of the asset.
        asset_owned = client.get_position(market_name)
        open_orders = client.get_open_orders(market_name)

        if asset_owned['size'] == 0.0 and not open_orders:
            # now we have the price of the asset and we have to decide which orders to place. We are going to place one 'sell' order on the levels that is exactly above the price and one 'buy' order that is on the level exactly below it, one stop loss 'sell' below the range and one stop loss 'buy' above the range. They are both limit orders and stop orders.
            
            current_price = get_ask_price(market_name)
            print(LINE_CLEAR,end=LINE_UP)
            trades +=1
            current_balance = client.get_total_usd_balance()
            buy_lev, sell_lev = level_finder(levels,current_price)
            print(f'have made {trades} trades, current balance: {current_balance}')

            if buy_lev:
                size = current_balance / buy_lev
                client.place_order(market=market_name,side='buy',price=buy_lev,size=size,type='limit')

            if sell_lev:
                size = current_balance / sell_lev
                client.place_order(market=market_name,side='sell',price=sell_lev,size=size,type='limit')

        if asset_owned['size'] > 0.0 and len(open_orders) == 1:
            # that means that one of the two orders that we put was filled so we now own that asset so we have to set the stop loss and take profit and cancel the other order.
            sell_size = asset_owned['size']

            # now we place the stop loss and take profit orders for buy or sell respectively. They both
            if asset_owned['side'] == 'buy':
                next_level = open_orders[0]['price']
                losing_price = asset_owned['entryPrice'] - (next_level - asset_owned['entryPrice']) / 2
                
                client.place_conditional_order(market=market_name,side='sell',trigger_price=losing_price+1,size=sell_size,type='stop',limit_price=losing_price)


            if asset_owned['side'] == 'sell':
                next_level = open_orders[0]['price']
                losing_price = asset_owned['entryPrice'] + (asset_owned['entryPrice'] - next_level) / 2

                client.place_conditional_order(market=market_name,side='buy',trigger_price=losing_price-1,size=sell_size,type='stop',limit_price=losing_price)

        if asset_owned['size'] > 0.0 and not open_orders:
            # that means that the only order placed was filled. So we have to put the take profit and stop loss.
            sell_size = asset_owned['size']

            if asset_owned['side'] == 'buy':
                # take profit 2% up and stop loss 1% down
                next_level = asset_owned['entryPrice']*1.02
                losing_price = asset_owned['entryPrice']*0.99
                
                client.place_conditional_order(market=market_name,side='sell',trigger_price=losing_price+1,size=sell_size,type='stop',limit_price=losing_price)
                client.place_conditional_order(market=market_name,side='sell',trigger_price=next_level+1,size=sell_size,type='take_profit',limit_price=next_level)
                
            
            if asset_owned['side'] == 'sell':
                # take profit 2% down and stop loss 1% up
                next_level = asset_owned['entryPrice']*1.01
                losing_price = asset_owned['entryPrice']*0.98
                
                client.place_conditional_order(market=market_name,side='buy',trigger_price=losing_price-1,size=sell_size,type='stop',limit_price=losing_price)
                client.place_conditional_order(market=market_name,side='buy',trigger_price=next_level-1,size=sell_size,type='take_profit',limit_price=next_level)

        if asset_owned['size'] == 0.0 and open_orders:
            # that means that the asset was sold either gotten profit or lost. So we have to clear all the orders and get ready to buy the next one.
            client.cancel_orders(market_name,conditional_orders=True)

        
        sleep(30)

get_levels_for_new_week('ETH-PERP',0.1,5,20)
# market = input("which market do you want to trade in: ")

# real_script(market,subaccount_name=None,buffer=0.5,colinear=3,depth=120) 


