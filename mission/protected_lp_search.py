"""LP coordinate ascent with protected cell profiles and leximin acceptance."""
from itertools import product
import math
import random

from .alns import remove
from .lp_grid_search import CellFeasibilityLP, plane_tables
from .search_state import FormationState

ALGORITHM = 'protected-cell-leximin-lp-v1'


def support_counts(state):
    return tuple(sum(len(c) for c in planes) for planes in state.counts)


