# currently a lot of games fall into the same reptitive moves.
# a question that naturally arises is how much randomness does self-play
# need before games become decisive?

settings = [("none", False, 0), ("ties", True, 0), ("ties + 5%", True, 0.05),
            ("ties + 10%", True, 0.01), ("ties + 20%", True, 0.2)]