"""The list of places listings come from.

Order matters: when two sources list the same event, the one earlier in this
list wins (so a specialist source beats the general tourism calendar).
To add a source, write a module with NAME, LINK and fetch(), then list it here.
"""

from . import (choose_chicago, classical_review, comedy_clubs, cpl, newberry, northwestern,
               theatre_in_chicago, uchicago)

SOURCES = {
    "ccr": classical_review,
    "tic": theatre_in_chicago,
    "comedy": comedy_clubs,
    "newberry": newberry,
    "uc": uchicago,
    "nu": northwestern,
    "cpl": cpl,
    "choose": choose_chicago,
}
