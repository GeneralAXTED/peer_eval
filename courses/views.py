from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from assessments.models import Review, ReviewAssignment, Submission
from .forms import AssignmentForm, CourseForm, JoinCourseForm, RubricCriterionForm
from .models import Assignment, Course


@login_required
def dashboard(request):
    user = request.user
    if user.is_instructor:
        courses = Course.objects.filter(instructor=user).prefetch_related('students', 'assignments')
        flagged_reviews = Review.objects.filter(
            is_flagged=True,
            review_assignment__submission__assignment__course__instructor=user,
        ).select_related(
            'review_assignment__submission__assignment',
            'review_assignment__reviewer',
        )
        return render(
            request,
            'courses/instructor_dashboard.html',
            {
                'courses': courses,
                'flagged_reviews': flagged_reviews,
            },
        )

    enrolled_courses = user.enrolled_courses.all().prefetch_related('assignments')
    pending_reviews = ReviewAssignment.objects.filter(
        reviewer=user,
        is_completed=False,
    ).select_related('submission__assignment__course')
    my_submissions = Submission.objects.filter(author=user).select_related('assignment__course')
    join_form = JoinCourseForm()

    return render(
        request,
        'courses/student_dashboard.html',
        {
            'enrolled_courses': enrolled_courses,
            'pending_reviews': pending_reviews,
            'my_submissions': my_submissions,
            'join_form': join_form,
        },
    )


@login_required
def course_create(request):
    if not request.user.is_instructor:
        messages.error(request, 'Only instructors can create courses.')
        return redirect('courses:dashboard')
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()
            messages.success(request, f'Course "{course.title}" created! Join code: {course.join_code}')
            return redirect('courses:course_detail', pk=course.pk)
    else:
        form = CourseForm()
    return render(request, 'courses/course_form.html', {'form': form})


@login_required
def course_join(request):
    if request.method == 'POST':
        form = JoinCourseForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['join_code'].strip().upper()
            course = Course.objects.filter(join_code=code).first()
            if not course:
                messages.error(request, 'Invalid course join code.')
            elif course.instructor == request.user:
                messages.info(request, 'You are the instructor of this course.')
            else:
                course.students.add(request.user)
                messages.success(request, f'Successfully joined {course.code}: {course.title}!')
                return redirect('courses:course_detail', pk=course.pk)
    return redirect('courses:dashboard')


@login_required
def course_detail(request, pk):
    course = get_object_or_404(Course.objects.prefetch_related('assignments', 'students'), pk=pk)
    is_member = course.instructor == request.user or course.students.filter(pk=request.user.pk).exists()
    if not is_member and not request.user.is_superuser:
        messages.error(request, 'You are not enrolled in this course.')
        return redirect('courses:dashboard')
    return render(request, 'courses/course_detail.html', {'course': course})


@login_required
def assignment_create(request, course_pk):
    course = get_object_or_404(Course, pk=course_pk)
    if course.instructor != request.user and not request.user.is_superuser:
        messages.error(request, 'Only the course instructor can create assignments.')
        return redirect('courses:course_detail', pk=course.pk)
    if request.method == 'POST':
        form = AssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.course = course
            assignment.save()
            messages.success(request, 'Assignment created! Now add rubric criteria.')
            return redirect('courses:assignment_detail', pk=assignment.pk)
    else:
        form = AssignmentForm()
    return render(request, 'courses/assignment_form.html', {'form': form, 'course': course})


@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(
        Assignment.objects.select_related('course').prefetch_related('criteria', 'submissions__author'),
        pk=pk,
    )
    course = assignment.course
    is_instructor = course.instructor == request.user or request.user.is_superuser
    is_student = course.students.filter(pk=request.user.pk).exists()
    if not is_instructor and not is_student:
        messages.error(request, 'Access denied.')
        return redirect('courses:dashboard')

    my_submission = Submission.objects.filter(assignment=assignment, author=request.user).first()
    my_review_assignments = ReviewAssignment.objects.filter(
        submission__assignment=assignment,
        reviewer=request.user,
    ).select_related('submission')
    criterion_form = RubricCriterionForm() if is_instructor else None

    return render(
        request,
        'courses/assignment_detail.html',
        {
            'assignment': assignment,
            'is_instructor': is_instructor,
            'my_submission': my_submission,
            'my_review_assignments': my_review_assignments,
            'criterion_form': criterion_form,
        },
    )


@login_required
def criterion_add(request, assignment_pk):
    assignment = get_object_or_404(Assignment.objects.select_related('course'), pk=assignment_pk)
    if assignment.course.instructor != request.user and not request.user.is_superuser:
        messages.error(request, 'Only the course instructor can modify the rubric.')
        return redirect('courses:assignment_detail', pk=assignment.pk)
    if request.method == 'POST':
        form = RubricCriterionForm(request.POST)
        if form.is_valid():
            criterion = form.save(commit=False)
            criterion.assignment = assignment
            criterion.save()
            messages.success(request, f'Added rubric criterion: {criterion.title}')
    return redirect('courses:assignment_detail', pk=assignment.pk)
