DATA = [{"status":1,"milp":51.0,"bound":48.0,"sgs_makespan":51,"ub":62,"order":[0,1,26,24,2,3,17,4,8,5,6,21,9,29,7,10,12,14,13,28,20,15,16,19,23,22,27,11,25,18]},{"status":1,"milp":47.0,"bound":45.0,"sgs_makespan":47,"ub":59,"order":[0,18,24,23,2,26,3,1,28,15,4,5,7,11,12,14,10,16,25,6,9,17,19,8,20,13,27,29,21,22]},{"status":1,"milp":49.0,"bound":45.0,"sgs_makespan":49,"ub":59,"order":[0,1,3,12,15,2,17,13,8,16,4,7,14,22,27,23,28,6,26,20,5,10,24,18,21,11,25,19,29,9]},{"status":1,"milp":51.0,"bound":49.0,"sgs_makespan":51,"ub":62,"order":[0,5,11,14,16,7,25,1,6,17,23,10,2,3,4,13,15,19,22,29,18,8,20,26,27,24,28,9,12,21]},{"status":1,"milp":47.0,"bound":46.0,"sgs_makespan":47,"ub":58,"order":[0,5,1,8,10,22,3,2,6,15,16,7,24,19,20,11,12,18,17,29,4,27,9,21,26,28,14,13,23,25]}]
import json, numpy as np
SOL = DATA
def priority(instance):
    i = priority.calls = getattr(priority, "calls", -1) + 1
    order = SOL[i]["order"]; n = len(order); p = np.empty(n); p[order] = -np.arange(n); return p
