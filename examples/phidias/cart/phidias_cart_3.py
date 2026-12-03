#
#
#

from phidias.Types import *
from phidias.Main import *
from phidias.Lib import *

from cart_model import *

import time

class CartInstance:

    _instance = None

    def __init__(self):
        CartInstance._instance = self
        self.cart = CartModel()

    def go_to(self, X, Y):
        self.cart.set_pos_target(X, Y)

    def target_got(self, threshold = 0.01):
        return self.cart.target_got(threshold)


class CartStart(Action):
    def execute(self):
        unused = CartInstance()


class CartGo(Action):
    def execute(self, x, y):
        CartInstance._instance.go_to(x(), y())

class target(Reactor):pass

class TargetSensor(Sensor):
    def sense(self):
        cart = CartInstance._instance
        tg = False
        while not(self.stopped()):
            time.sleep(0.05)
            if tg:
                if not(cart.target_got()):
                    tg = False
            else:
                if cart.target_got():
                    self.assert_belief(target())
                    tg = True

class go(Procedure): pass
class path_go(Procedure): pass
class path_next(Procedure): pass
class path_point(Belief): pass
class path_index(SingletonBelief): pass

def_vars("N", "X", "Y")

go() >> [ CartStart(),
         TargetSensor().start(),
         +path_point(1, 1.0, 0.0),
         +path_point(2, 1.5, 0.5),
         +path_point(3, 1.5, 1.0),
         +path_index(1),
         path_go() ]

path_go() / (path_index(N) & path_point(N, X, Y)) >> \
        [ CartGo(X, Y), -path_point(N,X,Y), path_next() ]
path_next() / +target() / path_index(N) >> [ "N = N + 1", +path_index(N), path_go() ]

PHIDIAS.run()
PHIDIAS.shell(globals())
