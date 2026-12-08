from config import ensure_default_config


def test_user_values_are_not_discarded():
    user_cfg = {
        "similarity_threshold": 0.95,
        "max_items": 7,
        "similarity_options": {"eps": 0.11},
    }
    out = ensure_default_config(user_cfg)
    # every value the user set must survive
    assert out["similarity_threshold"] == 0.95
    assert out["max_items"] == 7
    assert out["similarity_options"]["eps"] == 0.11


def test_missing_keys_are_filled_with_defaults():
    out = ensure_default_config({})
    assert out["similarity_threshold"] == 0.5
    assert out["similarity_options"]["method"] == "dbscan"
    assert out["preprocessing"]["remove_html"] is True


def test_user_does_not_mutate_caller_dict():
    user_cfg = {"max_items": 7}
    before = dict(user_cfg)
    ensure_default_config(user_cfg)
    assert user_cfg == before
