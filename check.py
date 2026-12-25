from common import load

o, sn = load()
P = o[o.post]
N = P[P.night]

print("Delivered orders:", len(o))
print("Night share %:", round(100 * P.night.mean(), 2))
print("Night margin:", round(N.cm.mean(), 2))
print("Day margin:", round(P[~P.night].cm.mean(), 2))
print("Margin by city:", N.groupby("city").cm.mean().round(2).to_dict())
print("Night repeat %:", round(100 * (N.customer_id.value_counts() >= 2).mean(), 2))