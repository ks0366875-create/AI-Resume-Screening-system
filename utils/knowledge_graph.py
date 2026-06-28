from __future__ import annotations

import networkx as nx


def build_technology_graph() -> nx.DiGraph:
    graph = nx.DiGraph()

    relationships = {
        "python": ["pandas", "numpy", "data analysis", "machine learning", "automation"],
        "sql": ["postgresql", "mysql", "sqlite", "database design"],
        "machine learning": ["tensorflow", "pytorch", "scikit-learn", "xgboost", "catboost"],
        "data visualization": ["matplotlib", "seaborn", "plotly", "tableau", "power bi"],
        "rest api": ["fastapi", "flask", "django rest"],
        "nlp": ["bert", "spacy", "nltk", "transformers"],
        "version control": ["git", "github"],
        "cloud": ["aws", "azure", "gcp"],
        "containerization": ["docker"],
        "backend development": ["api deployment", "microservices"],
    }

    for parent, children in relationships.items():
        graph.add_node(parent, type="concept")
        for child in children:
            graph.add_node(child, type="technology")
            graph.add_edge(parent, child)
            graph.add_edge(child, parent)

    return graph


def infer_concepts(graph: nx.DiGraph, tokens: list[str]) -> set[str]:
    inferred = set()
    for token in tokens:
        token_lower = token.lower()
        if token_lower in graph.nodes:
            inferred.add(token_lower)
            inferred.update(neighbor for neighbor in graph.neighbors(token_lower))
    return inferred
