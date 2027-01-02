import pytest

from geoinfra.network import shortest_path


def test_dijkstra_returns_minimum_weight_path() -> None:
    edges = [
        {
            "edge_id": "e1",
            "from_node": "A",
            "to_node": "B",
            "weight": 5,
            "directed": True,
        },
        {
            "edge_id": "e2",
            "from_node": "A",
            "to_node": "C",
            "weight": 2,
            "directed": True,
        },
        {
            "edge_id": "e3",
            "from_node": "C",
            "to_node": "B",
            "weight": 1,
            "directed": True,
        },
    ]
    result = shortest_path(edges, "A", "B")
    assert result is not None
    assert result.nodes == ("A", "C", "B")
    assert result.edges == ("e2", "e3")
    assert result.total_weight == 3


def test_undirected_edge_can_be_traversed_in_reverse() -> None:
    edges = [
        {
            "edge_id": "e1",
            "from_node": "A",
            "to_node": "B",
            "weight": 2,
            "directed": False,
        }
    ]
    result = shortest_path(edges, "B", "A")
    assert result is not None
    assert result.nodes == ("B", "A")


def test_disconnected_nodes_return_none() -> None:
    edges = [
        {
            "edge_id": "e1",
            "from_node": "A",
            "to_node": "B",
            "weight": 2,
            "directed": True,
        }
    ]
    assert shortest_path(edges, "A", "Z") is None


def test_negative_weight_is_rejected() -> None:
    edges = [
        {
            "edge_id": "e1",
            "from_node": "A",
            "to_node": "B",
            "weight": -1,
            "directed": True,
        }
    ]
    with pytest.raises(ValueError, match="invalid non-negative weight"):
        shortest_path(edges, "A", "B")
