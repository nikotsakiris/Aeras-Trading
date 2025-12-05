#  MarketData
from kucoin_futures.client import *

market_name = 'LTCUSDTM'


# getting the open orders
trade = Trade(key='62cbf13b3d5e1f0001ad0d65', secret='41de19ca-f937-4197-b1c9-e5bc16d54722', passphrase='nikomakesmoney', is_sandbox=False, url='https://api-futures.kucoin.com')

# orders = trade.get_order_list(status='active')['items']



# trade.create_limit_order(market_name,side='buy',lever='1',size=1,price='price')
# trade.create_stop_loss_order(market_name,side='sell',lever='1',size=1,price='50',stopPrice='50')



# getting the current balance
user = User(key='62cbf13b3d5e1f0001ad0d65',secret='41de19ca-f937-4197-b1c9-e5bc16d54722', passphrase='nikomakesmoney', is_sandbox=False, url='https://api-futures.kucoin.com')

# current_balance = float(user.get_account_overview('USDT')['accountEquity'])







# getting the current price
market = Market(url='https://api-futures.kucoin.com')
# current_price = float(market.get_current_mark_price(market_name)['indexPrice'])