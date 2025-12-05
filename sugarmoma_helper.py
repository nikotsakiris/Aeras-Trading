import datetime
import pandas as pd
from numpy import mean
import requests
# import os
import datetime
from time import sleep
# GET /markets
api_url = 'https://ftx.com/api'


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
  
def get_market(market_name):
    """
    Given a string of a market's name it returns a dataframe with all the current info about it.
    """

    # GET /markets/{market_name}
    path = f'/markets/{market_name}'
    url = api_url + path
    res = requests.get(url).json()
    return pd.DataFrame(res)['result']

def history(market_name, resolution= 86400,start_time=None,end_time=None, api_url = 'https://ftx.com/api'):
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

def decide(value,dataframe,levels, index=-1):
    """
    Given a value, a dataframe containing the value of the market on the recent past and a list of significant levels it determines whether we should buy.

    It returns one out of three strings:
    'up': it means that we predict that the price is going to go up so we buy or cover
    'down': it means that we predict that the price is going to go down so we sell or short
    'none': it means that we predict that the price is going to go down so we sell or short
    """
    for level in levels:
        if abs(level-value)/value < 0.0001:
            prices = dataframe['open'].tolist()
            prior = mean(prices[index-6:index])
            return 'up' if prior>=value else 'down',level
    return 'none',None

###############################################################
# setting up
###############################################################

