import matplotlib.pyplot as plt
import pandas as pd
from numpy import mean
import requests
import os
import datetime
from time import sleep
# GET /markets
api_url = 'https://ftx.com/api'

def plot(dataframe, edges=False, extremes=False, critical=False, buffer=0.25, clpoints=3,other_lines = []):
    """
    From a history dataframe it plots the opening price with respect to time.
    """
    plt.figure()
    plt.plot(dataframe['time'],dataframe['open'])
    if extremes: plot_extremes(dataframe)
    if edges: plot_edges(dataframe)
    if critical: plot_critical_levels(dataframe,buffer,clpoints)
    for level in other_lines:
        plt.axhline(y = level, color = 'purple', linestyle = '-')

    plt.show()
    
def plot_extremes(dataframe):
    """
    Given a prepped market history, it plots the extreme points.
    """
    rows_max = dataframe[dataframe['epoints'] == 'max']
    rows_min = dataframe[dataframe['epoints'] == 'min']


    plt.plot(rows_max['time'],rows_max['open'],'o', color='red')
    plt.plot(rows_min['time'],rows_min['open'],'o', color='green')

def ma(dataframe, depth = 20):
    """
    Given a dataframe for the history of some asset it returns a pandas dataframe with the moving average of the opening values and the time in which they came.
    """
    df = {
        'open':[],
        'time':[]
    }
    o_v, time = dataframe['open'].to_list(), dataframe['time'].to_list()

    for index in range(0,len(time),depth):
        value = sum(o_v[index:index+depth])/depth
        df['open'].append(value) 
        df['time'].append(time[index])
    return pd.DataFrame(df)

def with_edges(dataframe, depth=1):
    """
    Given a dataframe it returns a new dataframe but with an added column call 'edge' that has 3 possible values, 'n':no,'t':top,'b':bottom. 

    n: it is not a local maximum or minimum
    t: it is a local maximum
    b: it is a local minimum

    If given the extra argument of depth it automatically computes the moving average of the dataframe with the wanted depth.
    """

    if depth != 1: df = ma(dataframe, depth)
    else: df = dataframe

    price = df['open'].to_list()
    edges = ['n']

    for index in range(1,len(price)-1):
        if price[index] == max(price[index-1:index+2]): edges.append('t')
        elif price[index] == min(price[index-1:index+2]): edges.append('b')
        else: edges.append('n')
    edges.append('n')
    df['edge'] = edges

    top_times = df[df['edge'] == 't']['time'].to_list()
    bottom_times = df[df['edge'] == 'b']['time'].to_list()
    times = dataframe['time'].to_list()
    fin_edges = ['n' for i in times]
    for time in top_times:
        fin_edges[times.index(time)] = 't'
    for time in bottom_times:
        fin_edges[times.index(time)] = 'b'

    dataframe['edge'] = fin_edges
    return dataframe

def plot_edges(dataframe, orientation = 'v'):
    """
    Given a dataframe which has the edges marked it plots the value and indicates the edge points.

    The orientation of the lines can either be vertical 'v' or horizontal 'h'.
    """
    if 'edge' not in dataframe: df = with_edges(dataframe)
    else: df = dataframe

    ymin, ymax = min(df['open']), max(df['open'])

    maxs = df[df['edge']=='t']['time'].to_list()
    mins = df[df['edge']=='b']['time'].to_list()

    if orientation == 'v':
        plt.vlines(maxs,ymin, ymax,colors='red')
        plt.vlines(mins,ymin, ymax,colors='green')

def extreme_points(dataframe):
    """
    Given a dataframe with the column 'edge' it adds a new column called epoints.
    """
    epoints = ['n'] * len(dataframe)
    top_mean_indexes = list(dataframe[dataframe['edge']=='t'].index)
    bottom_mean_indexes = list(dataframe[dataframe['edge']=='b'].index)

    for start_index, end_index  in zip(top_mean_indexes[:-1],top_mean_indexes[1:]):
        part = dataframe[start_index:end_index]
        minima = part[part['open']==min(part['open'])].index.tolist()
        for mins in minima:
            epoints[mins] = 'min'
    
    for start_index, end_index  in zip(bottom_mean_indexes[:-1],bottom_mean_indexes[1:]):
        part = dataframe[start_index:end_index]
        maxima = part[part['open']==max(part['open'])].index.tolist()
        for maxs in maxima:
            epoints[maxs] = 'max'
    
    dataframe['epoints'] = epoints
    return dataframe

def prep(dataframe, depth=20):
    """
    Given a history dataframe it preps it with the two added columns of 'edge' and 'epoints'.
    """
    with_edges(dataframe,depth)
    extreme_points(dataframe)
    return dataframe

def critical_levels(dataframe, buffer = 0.25, colinear_points = 3, precent_difference= 1.5):
    """
    Given a preped dataframe it returns a list with all the critical levels. The way it will identify a critical level is that will go through each edge point and check if there is a specific amount of points in the specified precentage range. If it is then it is a critical level.
    """
    points = dataframe[dataframe['epoints'] != 'n']['open'].tolist()
    points.sort()
    taken = set()
    levels = []

    for point in points:
        if point in taken: continue
        # if levels:
        #     if precent_difference > 100*(point-levels[-1])/point: continue
        targ_range = (point*(100-buffer)/100, point*(100+buffer)/100)
        valid_points = set()

        for point in points:
            if point<=targ_range[1] and point>=targ_range[0]: valid_points.add(point)
            if point>targ_range[1]: break

        if len(valid_points) >= colinear_points:
            taken = taken.union(valid_points)
            levels.append(mean(list(valid_points)))
    


    return levels
   
def plot_critical_levels(dataframe, buffer = 0.25, colinear_points = 3):
    levels = critical_levels(dataframe,buffer,colinear_points)
    for level in levels:
        plt.axhline(y = level, color = 'purple', linestyle = '-')

def get_market(market_name):
    """
    Given a string of a market's name it returns a dataframe with all the current info about it.
    """

    # GET /markets/{market_name}
    path = f'/markets/{market_name}'
    url = api_url + path
    res = requests.get(url).json()
    return pd.DataFrame(res)['result']

def history(market_name, resolution= 86400,start_time=None,end_time=None):
    """
    Given a string of a market's name it returns a dataframe with all the history info about it from a specified start time given as three integers for year, month, day.

    If no value is given for resolution the resolution is days because 60 seconds * 60 minutes * 24 hours. The resolution is how many seconds pass between two values that we are going to have in our database. It can be inputed both as an integer and a string of the format 'number timeframe'.
    """  
    time_dic = {
        '15s':15,
        'm': 60,    
        '5m': 300,
        '15m': 900,
        'h': 3600,
        'd': 86400
    }
    
    if type(resolution) == str: resolution = time_dic[resolution]

    if not end_time and not start_time:
        path = f'/markets/{market_name}/candles?resolution={resolution}'
        url = api_url + path
        res = requests.get(url).json()
        df = pd.DataFrame(res['result'])
        df['date'] = pd.to_datetime(df['startTime'])
        df = df.drop(columns=['startTime'])
        return df
    
    elif end_time and not start_time:
        path = f'/markets/{market_name}/candles?resolution={resolution}&end_time={end_time}'
        url = api_url + path
        res = requests.get(url).json()
        df = pd.DataFrame(res['result'])
        df['date'] = pd.to_datetime(df['startTime'])
        df = df.drop(columns=['startTime'])
        return df

    elif not end_time and start_time:
        print('unable to preform, need an end date.')

    else:
        out = []
        
        while True:
            path = f'/markets/{market_name}/candles?resolution={resolution}&end_time={end_time}'
            url = api_url + path
            res = requests.get(url).json()
            df = pd.DataFrame(res['result'])
            df['date'] = pd.to_datetime(df['startTime'])
            df = df.drop(columns=['startTime'])

            # print(df['date'][0], end_time, start_time)

            if len(out)==0: 
                out = df.copy()

            else: 
                out = pd.concat([df,out],ignore_index=True)
            end_time = out['time'].tolist()[0]/1000

            if start_time*1000 > out['time'].tolist()[0]: 
                break
        return out

def get_ask_price(market_name):
    """
    Given a market name it returns the current market ask price.
    """
    data = requests.get(f'https://ftx.com/api/markets/{market_name}').json()
    return data['result']['ask']

def actual_decide(value,prior,levels):
    """
    Given a value, a dataframe containing the value of the market on the recent past and a list of significant levels it determines whether we should buy.

    It returns one out of three strings:
    'up': it means that we predict that the price is going to go up so we buy or cover
    'down': it means that we predict that the price is going to go down so we sell or short
    'none': it means that we predict that the price is going to go down so we sell or short
    """
    for level in levels:
        if abs(level-value)/value < 0.0001 or (level-value)*(level-prior)<0:
            return 'up' if prior>=value else 'down',level
    return 'none',None

def run_real(current_price,prior_price,asset, levels,initial_money,final_amount):
    """
    Given a test name it runs the simulation and prints the results.
    """
    #  stop at 50% overall loss
    if (final_amount-initial_money)*100/initial_money < -50 and not asset: 
        # plot(test,other_lines=lvls)
        # stop it
        return 'sell and stop'
    
    decision = actual_decide(current_price,prior_price,levels)
    if decision[0] == 'up':
        # the asset is value bought, the critical line it corresponds to, buy or sell
        if asset:
            if asset[2] == 'short' and asset[1] != decision[1]:
                # sell the short
                return 'sell and buy'
        if not asset: 
            return 'buy'

    if decision[0] == 'down':
        # the asset is value bought, the critical line it corresponds to
        if asset:
            if asset[2] == 'buy' and asset[1] != decision[1]:
                # sell the buy
                return 'sell and short'

        if not asset: 
            return 'short'

    if stop_loss(current_price,asset,levels): return 'sell'
    if out_range_win(current_price,asset,levels): return 'sell'
    return 'do nothing'

def decide(value,prices,levels, index=-1):
    """
    Given a value, a dataframe containing the value of the market on the recent past and a list of significant levels it determines whether we should buy.

    It returns one out of three strings:
    'up': it means that we predict that the price is going to go up so we buy or cover
    'down': it means that we predict that the price is going to go down so we sell or short
    'none': it means that we predict that the price is going to go down so we sell or short
    """
    # prices = dataframe['open'].tolist()
    # prior = prices[index-1]
    # for ind, level in enumerate(levels):
    #     if (level-value)*(level-prior)<0:
    #         if prior>=value:
    #             if ind < len(levels)-1: return 'up', level
    #         if ind > 0: return 'down',level
    # return 'none',None
    prior = mean(prices[index-6:index])
    for level in levels:
        # if abs(level-value)/value < 0.0001:
        
        if (level-value)*(level-prior)<0:
            return 'up' if prior>=value else 'down',level
    return 'none',None

def create_test(market,data_start,test_start,test_end, resolution = 'm', depth_for_edges = 20,resolution_for_data = 'm'):
    """"""
    
    data = history(market,resolution_for_data,data_start,test_start)
    prep(data,depth_for_edges)
    test = history(market,resolution,test_start,test_end)
    market = market.split('/')
    market = '>'.join(market)
    os.mkdir(f'tests/{market}_{data_start}_{resolution}')

    data.to_csv(f'tests/{market}_{data_start}_{resolution}/data.csv')
    test.to_csv(f'tests/{market}_{data_start}_{resolution}/test.csv')

def create_minute_test(market,date1, depth_for_edges = 20,enclosing_directory='tests',name=None,res = 'm'):
    """
    Given an initial date for the test. It creates a 5 day long data set and a 5 day test set.
    """
    date2 =  date1 + datetime.timedelta(days=5)
    date3 =  date2 + datetime.timedelta(days=5)
    data = history(market,'m',date1.timestamp(),date2.timestamp())
    prep(data,depth_for_edges)
    test = history(market,res,date2.timestamp(),date3.timestamp())
    market = market.split('/')
    market = '>'.join(market)
    day = date1.strftime("%m-%d-%Y")
    if not name: dirname = f'{enclosing_directory}/{market}_{day}_m'
    else:  dirname = f'{enclosing_directory}/{name}'
    os.mkdir(dirname)
    data.to_csv(dirname+'/data.csv')
    test.to_csv(dirname+'/test.csv')

def run_sim(test_name,initial_money=1000, buffer= 2, colinear=5 ,leverage=1,commission = 0.0004, depth = None,precentage_win = None,to_print=False):
    """
    Given a test name it runs the simulation and prints the results.
    """
    transactions = {
        'bought':[],
        'buy times':[],
        'sell times':[],
        'sold':[]
    }

    data = pd.read_csv(f'{test_name}/data.csv')
    test = pd.read_csv(f'{test_name}/test.csv')
    if depth: prep(data,depth)

    lvls = critical_levels(data,buffer,colinear)
    wins,losses, final_amount, asset = 0,0,initial_money, []

    prices = test['open'].tolist()
    times = test['time'].tolist()

    for index in range(7,len(prices)):
        #  stop at 50% overall loss
        
        value = prices[index]
        decision = decide(value,prices,lvls,index)

        if decision[0] == 'up':
            # the asset is value bought, the critical line it corresponds to, buy or sell
            if asset:
                if asset[2] == 'short' and asset[1] != decision[1]:
                    # sell the short
                    wins+=1
                    if precentage_win: final_amount *= 1 + precentage_win/100-commission
                    else: final_amount += final_amount*(leverage*(asset[0]-value)/asset[0]-commission)
                    # print(final_amount)
                    asset.clear()

            if not asset: 
                asset = [value,decision[1],'buy']
                transactions['bought'].append(value)
                transactions['buy times'].append(times[index])


        if decision[0] == 'down':
            # the asset is value bought, the critical line it corresponds to
            if asset:
                if asset[2] == 'buy' and asset[1] != decision[1]:
                    # sell the buy
                    wins+=1
                    if precentage_win: final_amount *= 1 + precentage_win/100-commission
                    else: final_amount += final_amount*(leverage*abs(value-asset[0])/asset[0]-commission)
                    
                    # print(final_amount)
                    transactions['sold'].append(value)
                    transactions['sell times'].append(times[index])
                    asset.clear()

            if not asset: asset = [value,decision[1],'short']
        
        if stop_loss(value,asset,lvls, 1):
            losses +=1
            if precentage_win: final_amount *= 1 - precentage_win/200-commission
            else: final_amount -= final_amount*(leverage*abs(value-asset[0])/(2*asset[0])+commission)
            transactions['sold'].append(value)
            transactions['sell times'].append(times[index])
            # print(final_amount)
            asset.clear()
        
        if out_range_win(value,asset,lvls):
            wins +=1
            if precentage_win: final_amount *= 1 + (precentage_win/100-commission)
            else: final_amount += final_amount*(leverage*abs(value-asset[0])/asset[0]-commission)
            transactions['sold'].append(value)
            transactions['sell times'].append(times[index])
            # print(final_amount)
            asset.clear()

    if to_print:
        if wins+losses == 0: print(f'${initial_money} - {test_name} --> made no trades')
        else: print(f'${initial_money} - {test_name} --> wins:{wins} / losses:{losses} / profit:${final_amount-initial_money} / win rate:{round(100*wins/(wins+losses),1)}%')
    return final_amount-initial_money, wins, losses, transactions

def out_range_win(current_value, owned, levels):
    """
    Given a list for the owned assets (value bought at, level it was bought at) and a list with all the levels given also the current value of the asset it returns whether we should cut our losses and sell.
    """
    if not owned:
        return False
    lvl = owned[1]
    lvl_index = levels.index(lvl)
    if owned[2] == 'buy':
        if lvl == levels[-1]:
            # what happens if we are at the top edge of our known range
            if ((current_value-lvl)/current_value)*100 > 1: return True
            else: return False
    
    if owned[2] == 'short':
        if lvl == levels[0]:
            # what happens if we are at the top edge of our known range
            if ((lvl-current_value)/current_value)*100 > 1: return True
            else: return False

def continuous_min_test(market_name,start_date,end_date,resolution_test='m',data_length = 5):
    """
    Given a date range it creates a directory "{name}_test" and then creates test of consecutive {data_length} day intervals from the beginning of the range to the end. It expects a datetime object as input for time.
    """
    # create the directory
    market = market_name.split('/')[0]
    time_between_dates = end_date - start_date
    days_between_dates = time_between_dates.days

    dirname = f'continuous_tests/{market}_{days_between_dates}_day_test'
    os.mkdir(dirname)
    for day in range(data_length,days_between_dates,data_length):
        start = start_date + datetime.timedelta(days=day-2*data_length)
        create_minute_test(market_name,start, enclosing_directory=dirname, name=start.strftime("%m-%d-%Y"),res=resolution_test)
        print(day)

def stop_loss(current_value, owned, levels, cap = 1):
    """
    Given a list for the owned assets (value bought at, level it was bought at) and a list with all the levels given also the current value of the asset it returns whether we should cut our losses and sell.
    """
    if not owned:
        return False
    lvl = owned[1]
    lvl_index = levels.index(lvl)
    if owned[2] == 'buy':
        if lvl == levels[-1]:
            # what happens if we are at the top edge of our known range
            if ((current_value-lvl)/current_value)*100 < -0.5: return True
            else: return False
        else:
            if (levels[lvl_index+1]-lvl)*(0.5/cap) < (lvl - current_value): return True
            else: return False
    
    if owned[2] == 'short':
        if lvl == levels[0]:
            # what happens if we are at the top edge of our known range
            if ((current_value-lvl)/current_value)*100 > 0.5: return True
            else: return False
        else:
            if (lvl-levels[lvl_index-1])*(0.5/cap) < (current_value - lvl): return True
            else: return False

def real_script(market_name,initial_amount,commision=0.0004,precent_of_account=2,buffer=0.1,colinear=4,manual=[]):
    """
    This is the function that we run when we actually invest our money.
    """
    LINE_UP = '\033[1A'
    LINE_CLEAR = '\x1b[2K'
    
    current_balance = initial_amount
    last_price, asset, wins, losses = 0, [], 0,0
    levels = []
    levels_start_date = None
    levels_start_date = datetime.datetime.now() + datetime.timedelta(days=-7)
    df = history(market_name,'m',levels_start_date.timestamp(), datetime.datetime.now().timestamp())
    prep(df)
    levels = critical_levels(df,buffer,colinear)
    levels.sort()
    last_price = get_ask_price(market_name)
    btc_price = last_price
    print('-------------------------------')
    print(f'The levels for the week are:')
    for index in range(0,len(levels)-3,3):
        if len(levels)-index < 3: print(*[round(level,2) for level in levels[index:]],sep='  ~  ')
        else: print(*[round(level,2) for level in levels[index:index+3]],sep='  ~  ')
    print('-------------------------------')

    if manual == []:
        while True:

            now = datetime.datetime.now()
            time_passed = now - levels_start_date

            if time_passed.days > 14:
                # refresh the levels if it gets past the last 5 days
                try:
                    levels_start_date = datetime.datetime.now() + datetime.timedelta(days=-7)
                    df = history(market_name,'m',levels_start_date.timestamp(), datetime.datetime.now().timestamp())
                    prep(df)
                    levels = critical_levels(df,buffer,colinear)
                    levels.sort()
                    last_price = btc_price
                    btc_price = get_ask_price(market_name)
                    print(f'{market_name} price: {btc_price}',end='\r')
                except:
                    print('could not connect to server', end='\r')
                    sleep(10)
                    continue
                # reset the initial amount for the time period
                initial_amount = current_balance
                print('-------------------------------')
                print(f'The levels for the week are:')
                for index in range(0,len(levels)-3,3):
                    if len(levels)-index < 3: print(*[round(level,2) for level in levels[index:]],sep='  ~  ')
                    else: print(*[round(level,2) for level in levels[index:index+3]],sep='  ~  ')
                print('-------------------------------')
                continue
            
            
            try:
                last_price = btc_price
                btc_price = get_ask_price(market_name)
                print(f'{market_name} price: {btc_price}',end='\r')
            except:
                print('could not connect to server', end='\r')
                sleep(10)
                continue
            
            decision = run_real(current_price=btc_price,prior_price=last_price,asset=asset,levels=levels,initial_money=initial_amount,final_amount=current_balance)
            if 'sell' in decision:
                if asset[2] == 'buy':
                    # we sell the asset that we bought

                    current_balance += amount*btc_price* (1 - commision)
                    if btc_price > asset[0]: 
                        wins +=1
                        result = 'win'
                    else: 
                        losses += 1
                        result = 'loss'
                
                else:
                    # we cover the asset that we shorted

                    current_balance += amount*(2*asset[0] - btc_price)* (1 - commision)
                    if  asset[0] > btc_price: 
                        wins += 1
                        result = 'win'
                    else: 
                        losses += 1
                        result = 'loss'

                win_prec = round(wins*100/(wins + losses),1)
                if wins + losses != 1:
                    print(LINE_UP, end=LINE_CLEAR)
                print(f'balance: ${round(current_balance,2)} // win precentage: {win_prec}%  ({wins}-{losses}) // {result}')

                asset.clear()

            if 'buy' in decision:
                # we buy the asset with all our money

                asset = [btc_price,actual_decide(btc_price,last_price,levels)[1],'buy']
                amount = current_balance/(btc_price*(1 + commision))
                asset.append(amount)
                current_balance = 0

            if 'short' in decision:
                # we short the asset with all our money

                asset = [btc_price,actual_decide(btc_price,last_price,levels)[1],'short']
                amount = current_balance/(btc_price*(1 + commision))
                asset.append(amount)
                current_balance = 0

            if 'stop' in decision:
                print('stopped trading for the week')
                while time_passed.days < 14:
                    now = datetime.datetime.now()
                    time_passed = now - levels_start_date
                    sleep(60*60)
            
            sleep(20)

    else:
        for btc_price in manual:

            now = datetime.datetime.now()
            time_passed = now - levels_start_date

            print(f'{market_name} price: {btc_price}',end='\r')
            
            decision = run_real(current_price=btc_price,prior_price=last_price,asset=asset,levels=levels,initial_money=initial_amount,final_amount=current_balance)
            if 'sell' in decision:
                if asset[2] == 'buy':
                    # we sell the asset that we bought

                    current_balance += amount*btc_price* (1 - commision)
                    if btc_price > asset[0]: 
                        wins +=1
                        result = 'win'
                    else: 
                        losses += 1
                        result = 'loss'
                
                else:
                    # we cover the asset that we shorted

                    current_balance += amount*(2*asset[0] - btc_price)* (1 - commision)
                    if  asset[0] > btc_price: 
                        wins += 1
                        result = 'win'
                    else: 
                        losses += 1
                        result = 'loss'

                win_prec = round(wins*100/(wins + losses),1)
                if wins + losses != 1:
                    print(LINE_UP, end=LINE_CLEAR)
                print(f'balance: ${round(current_balance,2)} // win precentage: {win_prec}%  ({wins}-{losses}) // {result}')

                asset.clear()

            if 'buy' in decision:
                # we buy the asset with all our money

                asset = [btc_price,actual_decide(btc_price,last_price,levels)[1],'buy']
                amount = current_balance/(btc_price*(1 + commision))
                asset.append(amount)
                current_balance = 0

            if 'short' in decision:
                # we short the asset with all our money

                asset = [btc_price,actual_decide(btc_price,last_price,levels)[1],'short']
                amount = current_balance/(btc_price*(1 + commision))
                asset.append(amount)
                current_balance = 0

            last_price = btc_price
            sleep(3)


def run_continuous_test(test_name,precentage_of_account = None, buffer= 0.1, initial_balance = 100, colinear = 5, leverage=1,to_plot=False,commission = 0.0004, depth = None,to_print=False):
    """
    It runs a continuous test given the parameters and name of the test.
    """
    dir_dates = [datetime.datetime.strptime(i, '%m-%d-%Y') for i in os.listdir(f'continuous_tests/{test_name}')]
    dir_dates.sort()
    tests = [i.strftime("%m-%d-%Y") for i in dir_dates]
    wins, losses, profit = 0, 0,0
    balance_tracker = []
    for test in tests:
        name = f'continuous_tests/{test_name}/{test}'
        money_inc, wins_inc, losses_inc, transactions = run_sim(test_name=name,initial_money=initial_balance,buffer=buffer,colinear=colinear,leverage=leverage,commission=commission,depth=depth,precentage_win=precentage_of_account,to_print=True)
        profit += money_inc
        wins += wins_inc
        losses += losses_inc
        initial_balance += money_inc
        balance_tracker.append(initial_balance)
    
    if to_plot:
        plt.figure()
        plt.plot(balance_tracker)
        plt.show()

    if wins+losses == 0:
        print('no trades')
    else: print(f'Final Result --> wins:{wins} / losses:{losses} / profit:${profit} / win rate:{round(100*wins/(wins+losses),1)}%')
    return balance_tracker


