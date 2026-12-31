import os
import sys
import json
import unused_module  # unused import

from collections import OrderedDict

def buggy_function(x):
    try:
        result = do_something(x)
    except:  # bare except - bad
        pass

def another_function():
    y = 1
    print(y)

class MyClass:
    def method(self):
        return 5

x = 5  # unused variable
unused_local = "never read"  # unused variable
print("hello")