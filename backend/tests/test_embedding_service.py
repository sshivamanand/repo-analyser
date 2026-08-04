from app.services.embedding_service import _BATCH_CHAR_BUDGET, _BATCH_SIZE, _make_batches


def test_small_input_is_a_single_batch():
    batches = _make_batches(["a", "b", "c"])
    assert batches == [["a", "b", "c"]]


def test_respects_item_count_cap():
    texts = ["x"] * (_BATCH_SIZE * 2 + 5)  # tiny items, so only the count cap should bind
    batches = _make_batches(texts)

    assert all(len(b) <= _BATCH_SIZE for b in batches)
    assert sum(len(b) for b in batches) == len(texts)


def test_respects_character_budget_even_under_the_item_cap():
    # 5 items well under _BATCH_SIZE, but each one alone is 60% of the char budget,
    # so at most 1 fits per batch without blowing the budget.
    big_chunk = "x" * int(_BATCH_CHAR_BUDGET * 0.6)
    texts = [big_chunk] * 5

    batches = _make_batches(texts)

    assert len(batches) == 5
    assert all(len(b) == 1 for b in batches)


def test_a_single_oversized_item_still_gets_its_own_batch():
    # An item bigger than the whole budget shouldn't be dropped or block forever -
    # it goes out alone rather than splitting the item itself.
    huge = "x" * (_BATCH_CHAR_BUDGET * 3)
    texts = ["small", huge, "small"]

    batches = _make_batches(texts)

    assert huge in [t for b in batches for t in b]
    assert sum(len(b) for b in batches) == 3


def test_preserves_order_across_batches():
    texts = [str(i) for i in range(_BATCH_SIZE + 10)]
    batches = _make_batches(texts)

    flattened = [t for b in batches for t in b]
    assert flattened == texts
