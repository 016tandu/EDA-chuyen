"""Explain one boosting tree using the leaf selected by LightGBM itself."""

from functools import lru_cache


@lru_cache(maxsize=2)
def _first_tree_paths(model):
    tree = model.dump_model(start_iteration=0, num_iteration=1)["tree_info"][0]
    names = model.feature_name()
    paths = {}
    branches = {}

    def visit(node, path):
        if "split_index" not in node:
            paths[node.get("leaf_index", 0)] = (path, node["leaf_value"])
            return "leaf-" + str(node.get("leaf_index", 0))
        key = "split-" + str(node["split_index"])
        branches[key] = []
        for branch in ("left", "right"):
            step = {
                "split": node["split_index"],
                "feature": names[node["split_feature"]],
                "operator": node["decision_type"],
                "threshold": node["threshold"],
                "branch": branch,
            }
            branches[key].append(visit(node[f"{branch}_child"], [*path, step]))
        return key

    root = visit(tree["tree_structure"], [])
    return paths, {"root": root, "branches": branches}


def first_tree_trace(model, row):
    leaf = int(model.predict(row, pred_leaf=True, start_iteration=0, num_iteration=1).ravel()[0])
    paths, topology = _first_tree_paths(model)
    steps, value = paths[leaf]
    return {"tree_index": 0, "tree_count": model.num_trees(), "leaf_index": leaf,
            "leaf_value": value, "steps": steps, "topology": topology}
