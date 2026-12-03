#
#
#

from phidias.Types import *
from phidias.Main import *
from phidias.Lib import *

class Ball(Procedure): pass
class verify_end(Procedure): pass

class expected_number(SingletonBelief): pass
class sequences(SingletonBelief): pass
class target_sequence(Belief): pass

def_vars("C", "N", "S")

Ball(C) / (expected_number(N) & target_sequence(N, C)) >> \
        [ "N = N + 1", +expected_number(N), verify_end(N) ]
Ball(C) / target_sequence(1, C) >> [ +expected_number(2) ]
Ball(C) >> [ show_line("Interrupted sequence"), +expected_number(1) ]

verify_end(N) / target_sequence(N, C)  >> [ ]
verify_end(N) / sequences(S) >> \
        [
         "S = S + 1",
         show_line("Found ", S, " sequences"),
         +sequences(S),
         +expected_number(1)
        ]

PHIDIAS.assert_belief(target_sequence(1,"verde"))
PHIDIAS.assert_belief(target_sequence(2,"rosso"))
PHIDIAS.assert_belief(target_sequence(3,"rosso"))
PHIDIAS.assert_belief(expected_number(1))
PHIDIAS.assert_belief(sequences(0))
PHIDIAS.run()
PHIDIAS.shell(globals())
