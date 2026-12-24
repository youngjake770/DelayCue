from delaycue.retrieval import safe_query,score_fusion
import pytest
@pytest.mark.suite('lexical-reuse')
def test_clean_query_and_fusion():
    assert 'amy' not in safe_query('amy@example.com missing scan')
    assert not safe_query('Token XYZZY')
    assert score_fusion([['b','b','a'],['a','b']])==[('a',1/61+1/62),('b',1/61+1/62)]
