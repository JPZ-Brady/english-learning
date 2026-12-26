"""Offline tests for the checks every AI-generated card must pass (ai_card.check), and for the saved data.

No API key and no network: importing ai_card only creates a client, it does not call the API.

python -m unittest -v test_ai_card
"""
import json
import unittest

import ai_card
from gen_examples import load_cards


def card(word, examples, question, options, answer, answer_sentence):
    return {"examples": [{"en": e, "zh": "中文翻译"} for e in examples],
            "quiz": {"question": question, "options": options, "answer": answer,
                     "answer_sentence": answer_sentence}}


SORT_OUT = card("sort sth out",
                ["I need to sort out my bank account this week.",
                 "She sorted the problem out with her landlord.",
                 "Can you help me sort my timetable out?"],
                "I need to ____ my visa before term starts.",
                ["sort out", "put off", "turn up", "work out"], 0,
                "I need to sort out my visa before term starts.")


class CheckTests(unittest.TestCase):
    def test_a_good_card_passes(self):
        self.assertEqual(ai_card.check(SORT_OUT, "sort sth out"), "")

    def test_every_example_must_use_the_phrase(self):
        bad = json.loads(json.dumps(SORT_OUT))
        bad["examples"][1]["en"] = "She sorted the problem with her landlord."
        self.assertIn("缺 out", ai_card.check(bad, "sort sth out"))

    def test_pronouns_in_a_phrase_may_change(self):
        # "pull your weight" written as "pull his weight" used to be rejected (README, re-run of 23 words)
        data = card("pull your weight",
                    ["He never pulls his weight in group projects.",
                     "Everyone has to pull their weight in a shared flat.",
                     "I try to pull my weight when we cook together."],
                    "If you don't ____ in the group, the others will notice.",
                    ["pull your weight", "push your luck", "lose your temper", "make your mind"], 0,
                    "If you don't pull your weight in the group, the others will notice.")
        self.assertEqual(ai_card.check(data, "pull your weight"), "")

    def test_curly_quotes_and_inflected_forms_are_accepted(self):
        self.assertTrue(ai_card.has("fry", ai_card.words("I fried the rice.")))
        self.assertTrue(ai_card.has("delivery", ai_card.words("Two deliveries came today.")))
        data = json.loads(json.dumps(SORT_OUT))
        data["examples"][0]["en"] = "She’s sorting it out right now."
        self.assertEqual(ai_card.check(data, "sort sth out"), "")

    def test_question_needs_exactly_one_blank(self):
        data = json.loads(json.dumps(SORT_OUT))
        data["quiz"]["question"] = "I need to ____ my ____ before term starts."
        self.assertIn("____", ai_card.check(data, "sort sth out"))

    def test_options_must_be_four_different_ones(self):
        data = json.loads(json.dumps(SORT_OUT))
        data["quiz"]["options"] = ["sort out", "sort out", "turn up", "work out"]
        self.assertIn("options", ai_card.check(data, "sort sth out"))

    def test_filled_blank_must_match_answer_sentence(self):
        data = json.loads(json.dumps(SORT_OUT))
        data["quiz"]["answer_sentence"] = "I need to work out my visa before term starts."
        self.assertIn("answer_sentence", ai_card.check(data, "sort sth out"))

    def test_word_after_the_blank_must_not_repeat_the_option(self):
        data = card("get on with sb",
                    ["I get on with my flatmates.", "Do you get on with your tutor?",
                     "She gets on with everyone on her course."],
                    "Do you ____ with your flatmates?",
                    ["get on with", "put up with", "run out of", "look forward to"], 0,
                    "Do you get on with with your flatmates?")
        self.assertIn("with", ai_card.check(data, "get on with sb"))

    def test_word_before_the_blank_must_not_repeat_the_option(self):
        data = card("turn up",
                    ["He turned up late.", "Turn up the heating.", "She didn't turn up."],
                    "Could you turn ____ the radio?",
                    ["turn up", "turn off", "put on", "take out"], 0,
                    "Could you turn turn up the radio?")
        self.assertIn("turn", ai_card.check(data, "turn up"))

    def test_answer_must_test_the_phrase_itself(self):
        # README: "Do you mind if I put the heating on?" once had "turn" as its answer
        sentence = "Do you mind if I put the heating on?"
        data = card(sentence, [sentence, "Do you mind if I put the heating on for an hour?",
                               "It's freezing - do you mind if I put the heating on?"],
                    "Do you mind if I ____ the heating on?", ["turn", "make", "take", "give"], 0,
                    "Do you mind if I turn the heating on?")
        self.assertIn("不是这个词", ai_card.check(data, sentence))


    def test_missing_parts_are_rejected(self):
        for path, value, message in ((("examples",), SORT_OUT["examples"][:2], "3 条"),
                                     (("examples", 0, "zh"), "", "空的"),
                                     (("quiz", "answer"), 4, "0 到 3")):
            data = json.loads(json.dumps(SORT_OUT))
            node = data
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            self.assertIn(message, ai_card.check(data, "sort sth out"))

    def test_a_single_word_must_be_in_every_example(self):
        # the saved card for "mate" had "My flatmate and I always cook dinner together" until 2026-12-26
        data = card("mate", ["My flatmate and I cook together.", "Cheers, mate!", "I met my best mate here."],
                    "Thanks for the lift, ____!", ["mate", "soup", "rain", "desk"], 0, "Thanks for the lift, mate!")
        self.assertIn("没用到这个词", ai_card.check(data, "mate"))
        data["examples"][0]["en"] = "My mates and I cook together."
        self.assertEqual(ai_card.check(data, "mate"), "")

    def test_a_single_word_must_be_the_answer(self):
        # the saved question for "empirical" asked for its opposite until 2026-12-26
        examples = ["Every claim needs empirical evidence.", "This is an empirical study.", "Empirical data came first."]
        data = card("empirical", examples,
                    "The professor said the lecture was too ____ and needed more real-world case studies.",
                    ["literary", "historical", "empirical", "theoretical"], 3,
                    "The professor said the lecture was too theoretical and needed more real-world case studies.")
        self.assertIn("不是这个词", ai_card.check(data, "empirical"))
        good = card("empirical", examples, "A theory needs ____ evidence.",
                    ["empirical", "fictional", "musical", "edible"], 0, "A theory needs empirical evidence.")
        self.assertEqual(ai_card.check(good, "empirical"), "")

    def test_a_whole_sentence_must_share_a_word_with_every_example(self):
        # one of the saved examples for "what do you do?" only described the question, until 2026-12-26
        sentence = "What time do you close?"
        data = card(sentence, ["What time do you close today?", "Excuse me, when do you close?", "I asked them, 'What time do you close?'"],
                    "I phoned the shop and asked: ____", [sentence, "Where are you?", "Who is it?", "How much is it?"], 0,
                    f"I phoned the shop and asked: {sentence}")
        self.assertEqual(ai_card.check(data, sentence), "")
        data["examples"][1]["en"] = "The shop shuts at six on Sundays."
        self.assertIn("没用到这个词", ai_card.check(data, sentence))

    def test_other_forms_of_a_single_word_count_as_the_word(self):
        for word, form in (("throw", "threw"), ("foot", "feet"), ("matrix", "matrices"), ("reps", "rep"),
                           ("annotation", "annotating"), ("quantisation", "quantised"), ("loaf", "loaves")):
            self.assertTrue(ai_card.related(word, [form]), f"{word} / {form}")
        for word, other in (("empirical", "theoretical"), ("report", "submit"), ("ballot", "vote"), ("mate", "flatmate"),
                            ("deadline", "dead"), ("landlord", "landed"), ("supervisor", "supermarket"), ("report", "repeat")):
            self.assertFalse(ai_card.related(word, [other]), f"{word} / {other}")


class SavedDataTests(unittest.TestCase):
    """The examples shipped in ai-examples.json must still pass the checks they were generated under."""

    @classmethod
    def setUpClass(cls):
        with open("ai-examples.json", encoding="utf-8") as f:
            cls.saved = json.load(f)
        cls.cards = load_cards()

    def test_every_word_in_the_deck_has_examples(self):
        self.assertEqual(set(self.cards) - set(self.saved), set())
        self.assertEqual(set(self.saved) - set(self.cards), set())

    def test_every_saved_card_passes_the_checks(self):
        failed = {w: p for w, d in self.saved.items() if (p := ai_card.check(d, w))}
        self.assertEqual(failed, {}, f"{len(failed)} saved cards fail the checks")


if __name__ == "__main__":
    unittest.main()
