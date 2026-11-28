import re
def zv_text(t):
    rep = {"deerhams":"dirhams","re-ordering":"reordering","stabilised":"stabilized","stock-outs":"stock outs",
           "feeler-based":"feeler based","fine-tuned":"fine tuned","analyses":"analyzes"}
    for a,b in rep.items(): t=re.sub(r"\b%s\b"%re.escape(a), b, t)
    t=re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])"," ",t)   # fast-moving -> fast moving, forty-two -> forty two
    return t
