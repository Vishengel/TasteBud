from common.util.data_util import chunk_generator


def test_chunk_generator_yields_remainder_as_last_chunk():
    actual = list(chunk_generator(range(5), 2))

    assert actual == [[0, 1], [2, 3], [4]]
