"""Explain one boosting tree using the leaf selected by LightGBM itself."""

from functools import lru_cache


@lru_cache(maxsize=12)
def _tree_paths(model, index):
    tree = model.dump_model(start_iteration=index, num_iteration=1)["tree_info"][0]
    names = model.feature_name()
    paths = {}
    branches = {}
    nodes = {}

    def visit(node, path):
        if "split_index" not in node:
            paths[node.get("leaf_index", 0)] = (path, node["leaf_value"])
            key = "leaf-" + str(node.get("leaf_index", 0))
            nodes[key] = {"leaf_index": node.get("leaf_index", 0), "leaf_value": node["leaf_value"]}
            return key
        key = "split-" + str(node["split_index"])
        nodes[key] = {"feature": names[node["split_feature"]], "operator": node["decision_type"],
                      "threshold": node["threshold"], "default_left": node["default_left"]}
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
    return paths, {"root": root, "branches": branches, "nodes": nodes}


def first_tree_trace(model, row):
    leaf = int(model.predict(row, pred_leaf=True, start_iteration=0, num_iteration=1).ravel()[0])
    return trace_for_leaf(model, 0, leaf)


def trace_for_leaf(model, index, leaf):
    paths, topology = _tree_paths(model, index)
    steps, value = paths[leaf]
    return {"tree_index": index, "tree_count": model.num_trees(), "leaf_index": leaf,
            "leaf_value": value, "steps": steps, "topology": topology}
