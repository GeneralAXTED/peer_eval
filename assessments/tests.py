from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from courses.models import Assignment, Course, RubricCriterion
from .models import CriterionScore, Review, ReviewAssignment, Submission
from .services import GradingService, MatchingService


class PeerEvalWorkflowTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(
            username='prof_ali', password='password123', role=User.Role.INSTRUCTOR
        )
        self.students = [
            User.objects.create_user(
                username=f'student_{i}', password='password123', role=User.Role.STUDENT
            )
            for i in range(1, 4)
        ]
        self.course = Course.objects.create(
            code='CS101',
            title='Algorithms',
            instructor=self.instructor,
        )
        self.course.students.add(*self.students)
        now = timezone.now()
        self.assignment = Assignment.objects.create(
            course=self.course,
            title='Sorting Analysis',
            description='Compare quicksort and mergesort.',
            submission_deadline=now + timedelta(days=3),
            review_deadline=now + timedelta(days=6),
            reviews_per_submission=2,
            is_anonymous=True,
        )
        self.c1 = RubricCriterion.objects.create(
            assignment=self.assignment, title='Correctness', max_score=10, weight=Decimal('1.50')
        )
        self.c2 = RubricCriterion.objects.create(
            assignment=self.assignment, title='Clarity', max_score=10, weight=Decimal('1.00')
        )
        self.submissions = [
            Submission.objects.create(
                assignment=self.assignment,
                author=s,
                content=f'Submission content by {s.username}',
            )
            for s in self.students
        ]

    def test_matching_service_no_self_review(self):
        created = MatchingService.allocate_peers(self.assignment)
        self.assertEqual(created, 6)  # 3 submissions * 2 reviewers each
        for ra in ReviewAssignment.objects.all():
            self.assertNotEqual(ra.submission.author, ra.reviewer)

    def test_grading_service_and_flagging(self):
        MatchingService.allocate_peers(self.assignment)
        ra = ReviewAssignment.objects.filter(submission=self.submissions[0]).first()
        review = Review.objects.create(
            review_assignment=ra,
            overall_comment='Good job!',
        )
        CriterionScore.objects.create(review=review, criterion=self.c1, score=Decimal('8.00'))
        CriterionScore.objects.create(review=review, criterion=self.c2, score=Decimal('9.00'))

        total = GradingService.calculate_review_total(review)
        # 8 * 1.5 + 9 * 1.0 = 21.00
        self.assertEqual(total, Decimal('21.00'))

        ra.is_completed = True
        ra.save()
        final = GradingService.update_submission_final_score(self.submissions[0])
        self.assertEqual(final, Decimal('21.00'))

        # Flagging should exclude the review from final_score
        review.is_flagged = True
        review.flag_reason = 'Unfair'
        review.save()
        final_after_flag = GradingService.update_submission_final_score(self.submissions[0])
        self.assertIsNone(final_after_flag)

    def test_complete_review_view_and_helpful_reputation(self):
        MatchingService.allocate_peers(self.assignment)
        ra = ReviewAssignment.objects.filter(submission=self.submissions[0]).first()
        reviewer = ra.reviewer
        author = ra.submission.author

        self.client.login(username=reviewer.username, password='password123')
        resp = self.client.post(
            reverse('assessments:complete_review', args=[ra.pk]),
            {
                'overall_comment': 'Very clear explanation.',
                'strengths': 'Good Big-O proof.',
                'improvements': 'Add a chart.',
                f'criterion_{self.c1.id}': '9',
                f'criterion_{self.c2.id}': '8',
            },
        )
        self.assertEqual(resp.status_code, 302)
        ra.refresh_from_db()
        self.assertTrue(ra.is_completed)

        # Author marks review as helpful -> reviewer gets +5 reputation
        self.client.login(username=author.username, password='password123')
        resp = self.client.post(reverse('assessments:mark_helpful', args=[ra.review.pk]))
        self.assertEqual(resp.status_code, 302)
        reviewer.refresh_from_db()
        self.assertEqual(reviewer.reputation_score, 5)
