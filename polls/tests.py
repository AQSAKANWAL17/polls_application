import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Choice, Question


def create_question(question_text, days):
    pub_date = timezone.now() + datetime.timedelta(days=days)
    return Question.objects.create(question_text=question_text, pub_date=pub_date)


class QuestionModelTests(TestCase):
    def test_was_published_recently_with_future_question(self):
        future_question = Question(
            pub_date=timezone.now() + datetime.timedelta(days=30)
        )
        self.assertIs(future_question.was_published_recently(), False)


class QuestionIndexViewTests(TestCase):
    def test_no_questions(self):
        response = self.client.get(reverse("polls:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No polls are available.")
        self.assertQuerySetEqual(response.context["latest_question_list"], [])

    def test_past_question(self):
        question = create_question("Past question.", days=-30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [question],
        )

    def test_future_question(self):
        create_question("Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertContains(response, "No polls are available.")
        self.assertQuerySetEqual(response.context["latest_question_list"], [])

    def test_future_question_and_past_question(self):
        past_question = create_question("Past question.", days=-30)
        create_question("Future question.", days=30)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [past_question],
        )

    def test_two_past_questions_are_ordered_newest_first(self):
        first_question = create_question("Past question 1.", days=-30)
        second_question = create_question("Past question 2.", days=-5)
        response = self.client.get(reverse("polls:index"))
        self.assertQuerySetEqual(
            response.context["latest_question_list"],
            [second_question, first_question],
        )


class QuestionDetailViewTests(TestCase):
    def test_future_question_returns_404(self):
        future_question = create_question("Future question.", days=5)
        response = self.client.get(
            reverse("polls:detail", args=(future_question.pk,))
        )
        self.assertEqual(response.status_code, 404)

    def test_past_question_is_displayed(self):
        past_question = create_question("Past question.", days=-5)
        response = self.client.get(
            reverse("polls:detail", args=(past_question.pk,))
        )
        self.assertContains(response, past_question.question_text)


class PollViewsTests(TestCase):
    def setUp(self):
        self.question = Question.objects.create(
            question_text="Favorite color?",
            pub_date=timezone.now(),
        )
        self.choice = Choice.objects.create(
            question=self.question,
            choice_text="Blue",
        )

    def test_vote_increments_choice_and_redirects_to_results(self):
        response = self.client.post(
            reverse("polls:vote", args=(self.question.pk,)),
            {"choice": self.choice.pk},
        )

        self.choice.refresh_from_db()
        self.assertEqual(self.choice.votes, 1)
        self.assertRedirects(
            response,
            reverse("polls:results", args=(self.question.pk,)),
        )

    def test_vote_without_choice_renders_error(self):
        response = self.client.post(
            reverse("polls:vote", args=(self.question.pk,)),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["error_message"],
            "You didn't select a choice.",
        )

    def test_vote_rejects_choice_from_another_question(self):
        other_question = Question.objects.create(
            question_text="Another question?",
            pub_date=timezone.now(),
        )
        other_choice = Choice.objects.create(
            question=other_question,
            choice_text="Green",
        )

        response = self.client.post(
            reverse("polls:vote", args=(self.question.pk,)),
            {"choice": other_choice.pk},
        )

        self.choice.refresh_from_db()
        other_choice.refresh_from_db()
        self.assertEqual(self.choice.votes, 0)
        self.assertEqual(other_choice.votes, 0)
        self.assertEqual(
            response.context["error_message"],
            "You didn't select a choice.",
        )
