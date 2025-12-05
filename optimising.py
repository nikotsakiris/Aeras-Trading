import statsmodels.api as sm
import pandas as pd
import numpy as np
from functions import *
import os
import matplotlib.pyplot as plt

# from sklearn import datasets ## imports datasets from scikit-learn


# def run_lin_regression(athlete_name,variables):
#     """
#     Given a saved athletes name it run a linear regression simulator that returns a model solution object that amongst others contains the coefficients for the different attributes that are given so that one can predict his workout speed.

#     useful attributes:

#     .predict(data) -- gives the estimated prediction given a data set
#     .summary() -- gives the total summary
#     .params -- gives the inputed parameters and their coefficients
#     .rsquared -- gives the r squared of the model

#     """

variables = ['buffer','colin']

nd = {}

data = pd.read_csv('optim_final.csv')

# # independent variables
# X = data[variables]
# X = sm.add_constant(X)

# # target dependent variable
# y = data['target']

# # Note the difference in argument order
# model = sm.OLS(y, X).fit()
# # returns the statistics
# print(model.summary())

    # return model



plt.figure()
plt.plot(data['buffer'],data['target'],'o')
plt.show()

plt.figure()
plt.plot(data['colin'],data['target'],'o')
plt.show()

