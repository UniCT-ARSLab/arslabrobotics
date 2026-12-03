#
#
#

from phidias.Types import *
from phidias.Main import *
from phidias.Lib import *

class Ball(Procedure): pass
class next_color(Procedure): pass

class expected_color(SingletonBelief): pass
class sequences(SingletonBelief): pass

def_vars("C", "N")

Ball("rosso") >> [ +expected_color("bianco") ]
Ball(C) / expected_color(C) >> [ next_color(C) ]
Ball(C) >> [ show_line("Interrupted sequence"), +expected_color("rosso") ]

next_color("rosso") >> [ +expected_color("bianco") ]
next_color("bianco") >> [ +expected_color("verde") ]
next_color("verde") / sequences(N) >> \
        [
         "N = N + 1",
         show_line("Found ", N, " sequences"),
         +sequences(N),
         +expected_color("rosso")
        ]

PHIDIAS.assert_belief(expected_color("rosso"))
PHIDIAS.assert_belief(sequences(0))
PHIDIAS.run()
PHIDIAS.shell(globals())
