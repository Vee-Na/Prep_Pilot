import random
from ..models import Question, Answer, make_hash
from .gemini import generate_questions

MAX_ATTEMPTS = 3


def pick_questions(user, interview_type, difficulty, topic, count):
    base = Question.objects.filter(
        interview_type=interview_type, difficulty=difficulty, topic=topic
    )

    # Questions this user has already been asked (answered or in any session)
    seen = set(
        Answer.objects.filter(session__user=user).values_list("question_id", flat=True)
    )

    available = list(base.exclude(id__in=seen))
    random.shuffle(available)
    chosen = available[:count]

    # Top up with Gemini if the bank is short
    attempts = 0
    while len(chosen) < count and attempts < MAX_ATTEMPTS:
        attempts += 1
        missing = count - len(chosen)
        avoid = list(base.values_list("text", flat=True)[:50])

        try:
            generated = generate_questions(
                interview_type, difficulty, missing + 2,
                topic.name if topic else None, avoid=avoid,
            )
        except Exception:
            break  # Gemini failed, so use what we have

        known = set(Question.objects.values_list("text_hash", flat=True))
        new = []
        for q in generated:
            h = make_hash(q["text"])
            if h in known:
                continue
            known.add(h)
            new.append(Question(
                text=q["text"],
                interview_type=interview_type,
                difficulty=difficulty,
                topic=topic,
                text_hash=h,
                source="ai",
                is_ai_generated=True,
            ))

        Question.objects.bulk_create(new, ignore_conflicts=True)

        fresh = Question.objects.filter(
            text_hash__in=[q.text_hash for q in new]
        ).exclude(id__in=[c.id for c in chosen])
        chosen.extend(list(fresh)[: count - len(chosen)])

    return chosen