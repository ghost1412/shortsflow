from engine.cold_open import SIGN_OFF


def test_goodbyes_and_plugs_are_no_teaser_but_ordinary_lines_are():
    for line in ("Maybe we can meet again in another year for an update.", "Thank you so much for having me.", "See you next time, everyone.",
                 "Please subscribe to the channel."):
        assert SIGN_OFF.search(line), line
    for line in ("We can thank open data for this result.", "Nobody had seen anything like it.", "The next step is peer review."):
        assert not SIGN_OFF.search(line), line
