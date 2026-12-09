# ---------- тело ----------
RACE = H.get("race", {"asian": 0., "caucasian": 1., "african": 0.})
h = HumanService.create_human(macro_detail_dict={"gender": 1.0, "age": H.get("age", .5), "muscle": H.get("muscle_macro", .4 + .6 * MU), "weight": H.get("weight", .6),
                                                 "proportions": H.get("proportions", .95), "height": H.get("height", .62), "cupsize": .5, "firmness": .5, "race": RACE})
h.name = "Hero"


def tgt(rel, w, name=None):
    TargetService.load_target(h, os.path.join(T, rel + ".target.gz"), weight=w * MU if "muscle" in rel else w, name=name)


if H.get("base_targets", True):
    for s in "lr":
        tgt(f"arms/{s}-upperarm-muscle-incr", 1.5); tgt(f"arms/{s}-upperarm-shoulder-muscle-incr", 1.4); tgt(f"arms/{s}-lowerarm-muscle-incr", 1.3)
        tgt(f"arms/{s}-lowerarm-scale-horiz-incr", .35); tgt(f"arms/{s}-lowerarm-scale-depth-incr", .35)
        tgt(f"legs/{s}-upperleg-muscle-incr", 1.0); tgt(f"legs/{s}-lowerleg-muscle-incr", 1.3); tgt(f"eyes/{s}-eye-scale-incr", .9); tgt(f"hands/{s}-hand-scale-incr", .5)
    for n, w in (("torso/torso-muscle-pectoral-incr", 1.3), ("torso/torso-muscle-dorsi-incr", 1.3), ("torso/torso-scale-horiz-incr", .25), ("neck/neck-scale-horiz-incr", .5), ("neck/neck-scale-depth-incr", .4), ("chin/chin-width-incr", .6),
                 ("chin/chin-prominent-incr", .5), ("chin/chin-bones-incr", .6), ("head/head-square", .4)):
        tgt(n, w)
for i, (rel, w) in enumerate(H.get("targets", [])):      # свои пропорции героя
    TargetService.load_target(h, os.path.join(T, rel + ".target.gz"), weight=w, name=f"own{i}")
TargetService.bake_targets(h)
